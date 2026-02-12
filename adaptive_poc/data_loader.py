"""
Data loader for the adaptive fashion labelling simulation PoC.

Loads existing data assets for simulation — NO VLM calls.
Combines ground truth test sets, cached VLM run outputs, the canonical
ontology, and brand DNA files into unified product records that the
simulation engine can process through its multi-gate pipeline.

Usage:
    loader = DataLoader()
    test_set = loader.load_test_set()
    vlm = loader.load_vlm_results()          # latest run
    products = loader.merge_products(test_set, vlm)
    ontology = loader.load_ontology()
    lookup = loader.build_ontology_lookup(ontology)
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_DEFAULT_TEST_SET = "data/test_set.json"
_RUNS_DIR = "data/runs"
_ONTOLOGY_PATH = "data/ontology.yaml"
_BRAND_DNA_DIR = "data/brand_dna"

# Pattern for run directory names: run_YYYYMMDD_HHMMSS_<hash> (optionally with _CACHED_ prefix)
_RUN_DIR_PATTERN = re.compile(
    r"^run_(\d{8}_\d{6})(?:_CACHED)?_[0-9a-f]+$"
)


def _detect_project_root() -> Path:
    """Walk up from this file to find the project root (contains .git)."""
    current = Path(__file__).resolve().parent
    for _ in range(10):
        if (current / ".git").exists():
            return current
        parent = current.parent
        if parent == current:
            break
        current = parent
    # Fallback: assume this file is at adaptive_poc/data_loader.py
    return Path(__file__).resolve().parent.parent


class DataLoader:
    """Load and merge all data assets required by the adaptive simulation.

    All file I/O is read-only. Missing files produce logged warnings and
    empty return values rather than exceptions, so the simulation can
    operate on partial data when developing or testing.

    Parameters
    ----------
    project_root : str or Path, optional
        Absolute path to the repository root.  Auto-detected from this
        file's location when omitted.
    """

    def __init__(self, project_root: str | Path | None = None) -> None:
        if project_root is not None:
            self.root = Path(project_root).resolve()
        else:
            self.root = _detect_project_root()
        logger.debug("DataLoader initialised with project root: %s", self.root)

    # ------------------------------------------------------------------
    # Ground truth test set
    # ------------------------------------------------------------------

    def load_test_set(self, path: str | None = None) -> list[dict]:
        """Load the ground truth test set.

        Parameters
        ----------
        path : str, optional
            Relative (to project root) or absolute path to the test set
            JSON file.  Defaults to ``accuracy_test_set_v5.json``.

        Returns
        -------
        list[dict]
            Product records from the ``"products"`` key. Each record
            contains at minimum ``product_id``, ``brand``, ``title``,
            ``category``, ``ground_truth``, and ``image_url``.
            Returns an empty list if the file cannot be loaded.
        """
        file_path = self._resolve_path(path or _DEFAULT_TEST_SET)
        data = self._load_json(file_path)
        if data is None:
            return []
        products = data.get("products", [])
        logger.info(
            "Loaded test set: %d products from %s",
            len(products),
            file_path.name,
        )
        return products

    # ------------------------------------------------------------------
    # VLM results
    # ------------------------------------------------------------------

    def load_vlm_results(self, run_id: str | None = None) -> list[dict]:
        """Load VLM extraction results from a completed accuracy run.

        Parameters
        ----------
        run_id : str, optional
            Run directory name or direct path.  When omitted, searches
            for results.json in the runs directory (flat file or
            subdirectory).

        Returns
        -------
        list[dict]
            Per-product result records from the ``"results"`` key.
            Returns an empty list on failure.
        """
        runs_dir = self.root / _RUNS_DIR

        # Try flat file first (standalone demo layout)
        flat_path = runs_dir / "results.json"
        if flat_path.is_file():
            data = self._load_json(flat_path)
            if data is not None:
                results = data.get("results", [])
                logger.info("Loaded VLM results: %d products (flat)", len(results))
                return results

        # Fall back to run subdirectory layout
        if run_id is None:
            run_id = self._detect_latest_run(runs_dir)
            if run_id is None:
                logger.warning("No VLM run directories found in %s", runs_dir)
                return []

        results_path = runs_dir / run_id / "results.json"
        data = self._load_json(results_path)
        if data is None:
            return []

        results = data.get("results", [])
        logger.info(
            "Loaded VLM results: %d products from run %s",
            len(results),
            run_id,
        )
        return results

    def get_available_runs(self) -> list[str]:
        """Return all available run IDs sorted newest-first.

        Returns
        -------
        list[str]
            Run directory names (e.g. ``["run_20260211_...", ...]``).
        """
        runs_dir = self.root / _RUNS_DIR
        if not runs_dir.is_dir():
            return []
        dirs = [
            d.name
            for d in runs_dir.iterdir()
            if d.is_dir() and d.name.startswith("run_") and (d / "results.json").exists()
        ]
        dirs.sort(reverse=True)
        return dirs

    # ------------------------------------------------------------------
    # Ontology
    # ------------------------------------------------------------------

    def load_ontology(self) -> dict:
        """Load the canonical ontology YAML.

        Returns
        -------
        dict
            Parsed YAML with keys ``departments``, ``top_level_categories``,
            and ``garment_categories``.  Returns an empty dict on failure.
        """
        file_path = self.root / _ONTOLOGY_PATH
        return self._load_yaml(file_path) or {}

    def build_ontology_lookup(self, ontology: dict) -> dict[str, dict]:
        """Build a category-name to attribute-set lookup from the ontology.

        Parameters
        ----------
        ontology : dict
            Parsed ontology as returned by :meth:`load_ontology`.

        Returns
        -------
        dict[str, dict]
            Mapping of category name (title-cased, e.g. ``"Dresses"``) to::

                {
                    "id": "dresses",
                    "top_level": "clothing",
                    "departments": ["female", "girls"],
                    "required_attrs": {"fibres", "fit", ...},
                    "optional_attrs": {"opacity", ...},
                    "all_attrs": {"fibres", "fit", "opacity", ...},
                }
        """
        lookup: dict[str, dict] = {}
        categories = ontology.get("garment_categories", [])
        for cat in categories:
            cat_name = cat.get("name", "")
            cat_id = cat.get("id", "")
            required = set(cat.get("attributes_required", []))
            optional = set(cat.get("attributes_optional", []))
            lookup[cat_name] = {
                "id": cat_id,
                "top_level": cat.get("top_level", ""),
                "departments": cat.get("departments", []),
                "required_attrs": required,
                "optional_attrs": optional,
                "all_attrs": required | optional,
            }
        logger.info(
            "Built ontology lookup: %d categories", len(lookup)
        )
        return lookup

    # ------------------------------------------------------------------
    # Brand DNA
    # ------------------------------------------------------------------

    def load_brand_dna(self, brand: str) -> dict | None:
        """Load brand DNA data for a specific brand.

        Searches for both JSON and Markdown brand DNA files.  JSON files
        are parsed and returned directly.  Markdown files are returned as
        ``{"format": "markdown", "content": <raw text>, "path": ...}``.

        The loader checks both the root ``docs/brand_dna/`` directory and
        the ``v2/`` subdirectory.  The v2 post-label calibration JSON is
        preferred when available.

        Parameters
        ----------
        brand : str
            Brand identifier as used in the test set (e.g. ``"ann_taylor"``,
            ``"country_road"``).

        Returns
        -------
        dict or None
            Brand DNA data, or ``None`` if no files are found for the brand.
        """
        brand_dir = self.root / _BRAND_DNA_DIR
        if not brand_dir.is_dir():
            logger.warning("Brand DNA directory not found: %s", brand_dir)
            return None

        brand_lower = brand.lower().replace(" ", "_")
        result: dict[str, Any] = {"brand": brand, "sources": []}

        # -- v2 post-label calibration JSON (highest priority) -----------
        v2_dir = brand_dir / "v2"
        if v2_dir.is_dir():
            for pattern in [
                f"{brand_lower}_post_label_calibration.json",
                f"{brand_lower}_pre_label_brand_dna.json",
            ]:
                path = v2_dir / pattern
                if path.is_file():
                    data = self._load_json(path)
                    if data is not None:
                        result["sources"].append(
                            {"type": "json", "version": "v2", "path": str(path), "data": data}
                        )

        # -- Root-level JSON (e.g. jaked_brand_dna.json) -----------------
        for name in sorted(brand_dir.iterdir()):
            if not name.is_file():
                continue
            name_lower = name.stem.lower().replace(" ", "_")
            if brand_lower not in name_lower:
                continue
            if name.suffix == ".json":
                data = self._load_json(name)
                if data is not None:
                    result["sources"].append(
                        {"type": "json", "version": "v1", "path": str(name), "data": data}
                    )
            elif name.suffix == ".md":
                content = self._load_text(name)
                if content is not None:
                    result["sources"].append(
                        {"type": "markdown", "version": "v1", "path": str(name), "content": content}
                    )

        if not result["sources"]:
            logger.debug("No brand DNA found for brand '%s'", brand)
            return None

        logger.info(
            "Loaded brand DNA for '%s': %d sources",
            brand,
            len(result["sources"]),
        )
        return result

    def load_all_brand_dna(self) -> dict[str, dict]:
        """Load brand DNA for all known brands.

        Returns
        -------
        dict[str, dict]
            Mapping of brand identifier to brand DNA dict.  Brands with
            no DNA files are omitted.
        """
        brand_dir = self.root / _BRAND_DNA_DIR
        if not brand_dir.is_dir():
            return {}

        # Collect brand identifiers from file names
        seen_brands: set[str] = set()
        for path in brand_dir.iterdir():
            if path.is_file() and path.suffix in (".json", ".md"):
                # Normalise: "JAKED_BRAND_DNA" -> "jaked"
                stem = path.stem.lower().replace(" ", "_")
                for suffix in [
                    "_brand_dna",
                    "_interview_brief",
                    "_post_label_calibration",
                    "_post_label_calibration_report",
                    "_pre_label_brand_dna",
                    "_pre_label_interview_brief",
                ]:
                    if stem.endswith(suffix):
                        stem = stem[: -len(suffix)]
                        break
                if stem:
                    seen_brands.add(stem)

        v2_dir = brand_dir / "v2"
        if v2_dir.is_dir():
            for path in v2_dir.iterdir():
                if path.is_file() and path.suffix in (".json", ".md"):
                    stem = path.stem.lower().replace(" ", "_")
                    for suffix in [
                        "_post_label_calibration",
                        "_post_label_calibration_report",
                        "_pre_label_brand_dna",
                        "_pre_label_interview_brief",
                    ]:
                        if stem.endswith(suffix):
                            stem = stem[: -len(suffix)]
                            break
                    if stem:
                        seen_brands.add(stem)

        result: dict[str, dict] = {}
        for brand in sorted(seen_brands):
            dna = self.load_brand_dna(brand)
            if dna is not None:
                result[brand] = dna
        return result

    # ------------------------------------------------------------------
    # Merge products
    # ------------------------------------------------------------------

    def merge_products(
        self,
        test_set: list[dict],
        vlm_results: list[dict],
    ) -> list[dict]:
        """Merge ground truth test set with VLM results into simulation-ready records.

        Each output record contains the ground truth (source of corrections
        in simulation) alongside the VLM predictions that the adaptive
        pipeline will refine.

        Products present in the test set but missing from VLM results are
        still included with empty VLM fields so the simulation can track
        coverage.

        Parameters
        ----------
        test_set : list[dict]
            Product records from :meth:`load_test_set`.
        vlm_results : list[dict]
            Result records from :meth:`load_vlm_results`.

        Returns
        -------
        list[dict]
            Merged records with the schema::

                {
                    "product_id": str,
                    "brand": str,
                    "title": str,
                    "vlm_category": str | None,
                    "vlm_confidence": float,
                    "vlm_attributes": dict,
                    "vlm_confidences": dict,     # per-attribute
                    "ground_truth": {
                        "category": str,
                        "department": str,
                        "attributes": dict,
                    },
                    "comparison": dict | None,
                    "image_url": str,
                    "description": str,
                    "colour": str,
                    "composition": str,
                    "retailer_category": str,
                }
        """
        # Index VLM results by product_id
        vlm_index: dict[str, dict] = {}
        for r in vlm_results:
            pid = r.get("product_id")
            if pid is not None:
                vlm_index[pid] = r

        merged: list[dict] = []
        matched = 0

        for product in test_set:
            pid = product.get("product_id", "")
            vlm = vlm_index.get(pid)

            overall_confidence = 0.0
            vlm_category: str | None = None
            vlm_attributes: dict = {}
            vlm_confidences: dict = {}
            comparison: dict | None = None

            if vlm is not None:
                matched += 1
                overall_confidence = float(vlm.get("confidence", 0.0))
                vlm_category = vlm.get("category")
                vlm_attributes = dict(vlm.get("vlm_attributes", {}))
                comparison = vlm.get("comparison")

                # Extract per-attribute confidences.
                # Some runs store them at the top level; others embed them
                # inside the trace.  Fall back to the overall confidence
                # when per-attribute data is unavailable.
                vlm_confidences = self._extract_attribute_confidences(
                    vlm, overall_confidence
                )

            gt = product.get("ground_truth", {})

            merged.append(
                {
                    "product_id": pid,
                    "brand": product.get("brand", ""),
                    "title": product.get("title", ""),
                    "vlm_category": vlm_category,
                    "vlm_confidence": overall_confidence,
                    "vlm_attributes": vlm_attributes,
                    "vlm_confidences": vlm_confidences,
                    "ground_truth": {
                        "category": gt.get("category", product.get("category", "")),
                        "department": gt.get("department", product.get("department", "")),
                        "attributes": dict(gt.get("attributes", {})),
                    },
                    "comparison": comparison,
                    "image_url": product.get("image_url", ""),
                    "description": product.get("description", ""),
                    "colour": product.get("colour", ""),
                    "composition": product.get("composition", ""),
                    "retailer_category": product.get("retailer_category", ""),
                }
            )

        unmatched = len(test_set) - matched
        logger.info(
            "Merged %d products (%d matched VLM results, %d unmatched)",
            len(merged),
            matched,
            unmatched,
        )
        if unmatched > 0:
            logger.warning(
                "%d test-set products had no corresponding VLM result",
                unmatched,
            )
        return merged

    # ------------------------------------------------------------------
    # Filtering helpers
    # ------------------------------------------------------------------

    def filter_by_brand(self, products: list[dict], brand: str) -> list[dict]:
        """Filter merged product records to a single brand.

        Parameters
        ----------
        products : list[dict]
            Product records (from :meth:`merge_products` or :meth:`load_test_set`).
        brand : str
            Brand identifier (case-insensitive).

        Returns
        -------
        list[dict]
            Filtered subset of products.
        """
        brand_lower = brand.lower()
        return [p for p in products if p.get("brand", "").lower() == brand_lower]

    def get_available_brands(self, products: list[dict]) -> list[str]:
        """Get sorted list of unique brand identifiers in the dataset.

        Parameters
        ----------
        products : list[dict]
            Product records.

        Returns
        -------
        list[str]
            Sorted unique brand names.
        """
        return sorted({p.get("brand", "") for p in products if p.get("brand")})

    def filter_by_category(self, products: list[dict], category: str) -> list[dict]:
        """Filter products to those whose ground truth category matches.

        Parameters
        ----------
        products : list[dict]
            Product records.
        category : str
            Category name (case-insensitive).

        Returns
        -------
        list[dict]
            Filtered subset of products.
        """
        cat_lower = category.lower()
        return [
            p
            for p in products
            if p.get("ground_truth", {}).get("category", "").lower() == cat_lower
        ]

    def get_available_categories(self, products: list[dict]) -> list[str]:
        """Get sorted list of unique ground truth categories.

        Parameters
        ----------
        products : list[dict]
            Product records.

        Returns
        -------
        list[str]
            Sorted unique category names.
        """
        return sorted(
            {
                p.get("ground_truth", {}).get("category", "")
                for p in products
                if p.get("ground_truth", {}).get("category")
            }
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _resolve_path(self, path: str) -> Path:
        """Resolve a path that may be relative to the project root."""
        p = Path(path)
        if p.is_absolute():
            return p
        return self.root / p

    def _load_json(self, path: Path) -> dict | None:
        """Load and parse a JSON file, returning None on any failure."""
        if not path.is_file():
            logger.warning("JSON file not found: %s", path)
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            logger.error("Failed to load JSON %s: %s", path, exc)
            return None

    def _load_yaml(self, path: Path) -> dict | None:
        """Load and parse a YAML file, returning None on any failure."""
        if not path.is_file():
            logger.warning("YAML file not found: %s", path)
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        except (yaml.YAMLError, OSError) as exc:
            logger.error("Failed to load YAML %s: %s", path, exc)
            return None

    def _load_text(self, path: Path) -> str | None:
        """Load a text file, returning None on any failure."""
        if not path.is_file():
            logger.warning("Text file not found: %s", path)
            return None
        try:
            return path.read_text(encoding="utf-8")
        except OSError as exc:
            logger.error("Failed to read %s: %s", path, exc)
            return None

    def _detect_latest_run(self, runs_dir: Path) -> str | None:
        """Find the most recent run directory by name (lexicographic sort).

        Run directories follow the pattern ``run_YYYYMMDD_HHMMSS_<hash>``
        so sorting by name gives chronological order.  Only directories
        that actually contain a ``results.json`` file are considered.

        Parameters
        ----------
        runs_dir : Path
            The ``experiments/output/runs/`` directory.

        Returns
        -------
        str or None
            The run directory name, or None if no valid runs exist.
        """
        if not runs_dir.is_dir():
            return None
        candidates = [
            d.name
            for d in runs_dir.iterdir()
            if d.is_dir()
            and d.name.startswith("run_")
            and (d / "results.json").exists()
        ]
        if not candidates:
            return None
        candidates.sort(reverse=True)
        latest = candidates[0]
        logger.info("Auto-detected latest run: %s", latest)
        return latest

    def _extract_attribute_confidences(
        self,
        vlm_result: dict,
        default_confidence: float,
    ) -> dict[str, float]:
        """Extract per-attribute confidence scores from a VLM result record.

        The confidence data may live in several places depending on the
        pipeline version:

        1. Top-level ``attribute_confidences`` dict (preferred).
        2. Inside ``enriched.attribute_confidences`` — the incremental
           pipeline stores per-attribute confidences here.
        3. Inside ``trace.stages`` — the finalize stage output often has
           ``attribute_confidences``.
        4. Fallback: assign ``default_confidence`` to every attribute in
           ``vlm_attributes``.

        Parameters
        ----------
        vlm_result : dict
            A single product result from the VLM results file.
        default_confidence : float
            The overall product confidence to use as a fallback.

        Returns
        -------
        dict[str, float]
            Mapping of attribute name to confidence score.
        """
        # (1) Top-level attribute_confidences
        top_level = vlm_result.get("attribute_confidences")
        if isinstance(top_level, dict) and top_level:
            return {k: float(v) for k, v in top_level.items()}

        # (2) Enriched dict — incremental pipeline stores per-attr confidences here
        enriched = vlm_result.get("enriched", {})
        if isinstance(enriched, dict):
            enriched_conf = enriched.get("attribute_confidences")
            if isinstance(enriched_conf, dict) and enriched_conf:
                return {k: float(v) for k, v in enriched_conf.items()}

        # (3) Search inside trace stages
        trace = vlm_result.get("trace", {})
        stages = trace.get("stages", [])
        for stage in reversed(stages):  # search from last stage backwards
            output = stage.get("output", {})
            attr_conf = output.get("attribute_confidences")
            if isinstance(attr_conf, dict) and attr_conf:
                return {k: float(v) for k, v in attr_conf.items()}

        # (4) Fallback — uniform confidence for all extracted attributes
        vlm_attrs = vlm_result.get("vlm_attributes", {})
        if vlm_attrs:
            return {attr: default_confidence for attr in vlm_attrs}

        return {}
