"""
Overlay Manager — CRUD, versioning, and application of brand overlays.

The overlay manager is the core of the adaptive system. It:
1. Loads/saves overlay files (YAML) per brand
2. Applies overlays to product data (category + attribute constraints)
3. Generates new overlay entries from stylist corrections
4. Tracks version history and change attribution
"""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from adaptive_poc.models import (
    AttributeOverride,
    BrandLanguageMapping,
    BrandOverlays,
    BrandValueException,
    CategoryOverride,
    GateDecision,
    OverlayType,
)


class OverlayManager:
    """Manages brand-specific overlay files."""

    def __init__(self, storage_dir: str | Path):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._overlays: Dict[str, BrandOverlays] = {}

    # =========================================================================
    # LOAD / SAVE
    # =========================================================================

    def load_brand(self, brand: str) -> BrandOverlays:
        """Load overlay files for a brand, or create empty."""
        brand_dir = self.storage_dir / brand
        if brand_dir.exists():
            overlays = self._load_from_dir(brand, brand_dir)
        else:
            overlays = BrandOverlays(brand=brand)
        self._overlays[brand] = overlays
        return overlays

    def save_brand(self, brand: str) -> Path:
        """Save overlay files for a brand."""
        overlays = self._overlays.get(brand)
        if not overlays:
            raise ValueError(f"No overlays loaded for brand: {brand}")

        brand_dir = self.storage_dir / brand
        brand_dir.mkdir(parents=True, exist_ok=True)

        # Save each overlay type
        self._save_yaml(
            brand_dir / "category_overrides.yaml",
            [self._entry_to_dict(o) for o in overlays.category_overrides],
        )
        self._save_yaml(
            brand_dir / "attribute_overrides.yaml",
            [self._entry_to_dict(o) for o in overlays.attribute_overrides],
        )
        self._save_yaml(
            brand_dir / "value_exceptions.yaml",
            [self._entry_to_dict(o) for o in overlays.value_exceptions],
        )
        self._save_yaml(
            brand_dir / "language_mappings.yaml",
            [self._entry_to_dict(o) for o in overlays.language_mappings],
        )
        # Save metadata
        self._save_yaml(brand_dir / "metadata.yaml", {
            "brand": brand,
            "version": overlays.version,
            "total_entries": overlays.total_entries,
            "change_log": overlays.change_log,
        })

        return brand_dir

    def get_brand(self, brand: str) -> BrandOverlays:
        """Get loaded overlays for a brand."""
        if brand not in self._overlays:
            return self.load_brand(brand)
        return self._overlays[brand]

    # =========================================================================
    # APPLY OVERLAYS
    # =========================================================================

    def apply_category_overlays(
        self,
        brand: str,
        vlm_category: str,
        product_title: str = "",
    ) -> Tuple[str, float, List[str]]:
        """
        Apply category overrides. Returns (final_category, confidence_adj, notes).
        """
        overlays = self.get_brand(brand)
        notes = []
        confidence_adj = 0.0
        final_category = vlm_category

        for override in overlays.category_overrides:
            # Check if brand term matches product title or VLM category
            term_lower = override.brand_term.lower()
            title_lower = product_title.lower()
            cat_lower = vlm_category.lower()

            if term_lower in title_lower or term_lower == cat_lower:
                if override.canonical_category.lower() != cat_lower:
                    final_category = override.canonical_category
                    confidence_adj = 0.15  # Boost for overlay correction
                    notes.append(
                        f"Category override: '{override.brand_term}' → "
                        f"'{override.canonical_category}' (was '{vlm_category}')"
                    )
                    break

        return final_category, confidence_adj, notes

    def apply_attribute_overlays(
        self,
        brand: str,
        category: str,
        attributes: Dict[str, Any],
        confidences: Dict[str, float],
    ) -> Tuple[Dict[str, Any], Dict[str, float], List[str]]:
        """
        Apply attribute overrides, value exceptions, and language mappings.
        Returns (final_attrs, final_confidences, notes).
        """
        overlays = self.get_brand(brand)
        final_attrs = dict(attributes)
        final_confs = dict(confidences)
        notes = []
        cat_lower = category.lower()

        # 1. Apply language mappings (normalize brand terms to canonical)
        for mapping in overlays.language_mappings:
            attr = mapping.attribute
            if attr not in final_attrs:
                continue
            scope_match = (
                mapping.category_scope is None
                or mapping.category_scope.lower() == cat_lower
            )
            if scope_match and str(final_attrs[attr]).lower() == mapping.brand_term.lower():
                old_val = final_attrs[attr]
                final_attrs[attr] = mapping.canonical_value
                final_confs[attr] = min(final_confs.get(attr, 0.5) + 0.1, 1.0)
                notes.append(
                    f"Language map: {attr} '{old_val}' → '{mapping.canonical_value}'"
                )

        # 2. Apply attribute overrides (correct known wrong values)
        for override in overlays.attribute_overrides:
            attr = override.attribute
            if attr not in final_attrs:
                continue
            scope_match = (
                override.scope == "brand_wide"
                or override.category.lower() == cat_lower
            )
            if scope_match and str(final_attrs[attr]).lower() == override.wrong_value.lower():
                old_val = final_attrs[attr]
                final_attrs[attr] = override.correct_value
                final_confs[attr] = min(final_confs.get(attr, 0.5) + 0.15, 1.0)
                notes.append(
                    f"Attribute override: {attr} '{old_val}' → '{override.correct_value}'"
                )

        # 3. Apply value exceptions (block forbidden values)
        for exception in overlays.value_exceptions:
            attr = exception.attribute
            if attr not in final_attrs:
                continue
            scope_match = (
                exception.category_scope is None
                or exception.category_scope.lower() == cat_lower
            )
            if scope_match and str(final_attrs[attr]).lower() == exception.blocked_value.lower():
                old_val = final_attrs[attr]
                if exception.fallback_value:
                    final_attrs[attr] = exception.fallback_value
                    notes.append(
                        f"Value exception: {attr} '{old_val}' blocked → "
                        f"fallback '{exception.fallback_value}' ({exception.reason})"
                    )
                else:
                    del final_attrs[attr]
                    final_confs.pop(attr, None)
                    notes.append(
                        f"Value exception: {attr} '{old_val}' blocked and removed "
                        f"({exception.reason})"
                    )

        return final_attrs, final_confs, notes

    # =========================================================================
    # GENERATE OVERLAYS FROM CORRECTIONS
    # =========================================================================

    def generate_overlays_from_correction(
        self,
        brand: str,
        product_id: str,
        pass_number: int,
        correction_type: str,
        category: str = "",
        attribute: str = "",
        wrong_value: str = "",
        correct_value: str = "",
        product_title: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Transform a stylist correction into overlay entries.
        Returns list of generated overlay descriptions.
        """
        overlays = self.get_brand(brand)
        generated = []

        if correction_type == "category":
            # Check if we already have an override for this brand_term
            existing_same = any(
                o.brand_term.lower() == wrong_value.lower()
                and o.canonical_category.lower() == correct_value.lower()
                for o in overlays.category_overrides
            )
            # Check for CONFLICTING overrides (same brand_term, different target)
            conflicting = any(
                o.brand_term.lower() == wrong_value.lower()
                and o.canonical_category.lower() != correct_value.lower()
                for o in overlays.category_overrides
            )
            # Only create override if: no existing same, no conflict
            # Conflicting overrides (e.g. Bottoms→Jeans AND Bottoms→Trousers)
            # indicate 1:many mapping — these shouldn't be auto-applied
            if not existing_same and not conflicting:
                override = CategoryOverride(
                    brand_term=wrong_value,
                    canonical_category=correct_value,
                    source_pass=pass_number,
                    source_product_id=product_id,
                )
                overlays.category_overrides.append(override)
                generated.append({
                    "type": "category_override",
                    "brand_term": wrong_value,
                    "canonical_category": correct_value,
                })
            elif conflicting:
                # Remove the conflicting override — ambiguous mapping
                overlays.category_overrides = [
                    o for o in overlays.category_overrides
                    if o.brand_term.lower() != wrong_value.lower()
                ]

        elif correction_type == "attribute":
            # Check for repeating pattern (same wrong value for same attr+category)
            existing = any(
                o.attribute == attribute
                and o.category.lower() == category.lower()
                and o.wrong_value.lower() == wrong_value.lower()
                for o in overlays.attribute_overrides
            )
            if not existing:
                override = AttributeOverride(
                    category=category,
                    attribute=attribute,
                    wrong_value=wrong_value,
                    correct_value=correct_value,
                    source_pass=pass_number,
                    source_product_id=product_id,
                )
                overlays.attribute_overrides.append(override)
                generated.append({
                    "type": "attribute_override",
                    "category": category,
                    "attribute": attribute,
                    "wrong_value": wrong_value,
                    "correct_value": correct_value,
                })

        elif correction_type == "value_exception":
            existing = any(
                o.attribute == attribute
                and o.blocked_value.lower() == wrong_value.lower()
                for o in overlays.value_exceptions
            )
            if not existing:
                exception = BrandValueException(
                    attribute=attribute,
                    blocked_value=wrong_value,
                    category_scope=category if category else None,
                    fallback_value=correct_value if correct_value else None,
                    reason=f"Corrected in pass {pass_number}",
                    source_pass=pass_number,
                    source_product_id=product_id,
                )
                overlays.value_exceptions.append(exception)
                generated.append({
                    "type": "value_exception",
                    "attribute": attribute,
                    "blocked_value": wrong_value,
                })

        elif correction_type == "language":
            existing = any(
                o.attribute == attribute
                and o.brand_term.lower() == wrong_value.lower()
                for o in overlays.language_mappings
            )
            if not existing:
                mapping = BrandLanguageMapping(
                    brand_term=wrong_value,
                    canonical_value=correct_value,
                    attribute=attribute,
                    category_scope=category if category else None,
                    source_pass=pass_number,
                    source_product_id=product_id,
                )
                overlays.language_mappings.append(mapping)
                generated.append({
                    "type": "language_mapping",
                    "brand_term": wrong_value,
                    "canonical_value": correct_value,
                    "attribute": attribute,
                })

        if generated:
            overlays.increment_version(
                f"Pass {pass_number}: {len(generated)} new entries from {product_id}"
            )

        return generated

    # =========================================================================
    # INTERNAL HELPERS
    # =========================================================================

    def _load_from_dir(self, brand: str, brand_dir: Path) -> BrandOverlays:
        overlays = BrandOverlays(brand=brand)

        cat_path = brand_dir / "category_overrides.yaml"
        if cat_path.exists():
            data = self._load_yaml(cat_path)
            overlays.category_overrides = [
                CategoryOverride(**d) for d in (data or [])
            ]

        attr_path = brand_dir / "attribute_overrides.yaml"
        if attr_path.exists():
            data = self._load_yaml(attr_path)
            overlays.attribute_overrides = [
                AttributeOverride(**d) for d in (data or [])
            ]

        exc_path = brand_dir / "value_exceptions.yaml"
        if exc_path.exists():
            data = self._load_yaml(exc_path)
            overlays.value_exceptions = [
                BrandValueException(**d) for d in (data or [])
            ]

        lang_path = brand_dir / "language_mappings.yaml"
        if lang_path.exists():
            data = self._load_yaml(lang_path)
            overlays.language_mappings = [
                BrandLanguageMapping(**d) for d in (data or [])
            ]

        meta_path = brand_dir / "metadata.yaml"
        if meta_path.exists():
            meta = self._load_yaml(meta_path)
            if meta:
                overlays.version = meta.get("version", 0)
                overlays.change_log = meta.get("change_log", [])

        return overlays

    @staticmethod
    def _load_yaml(path: Path) -> Any:
        with open(path) as f:
            return yaml.safe_load(f)

    @staticmethod
    def _save_yaml(path: Path, data: Any):
        with open(path, "w") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)

    @staticmethod
    def _entry_to_dict(entry) -> Dict[str, Any]:
        """Convert a dataclass entry to a dict for serialization."""
        from dataclasses import asdict
        return asdict(entry)
