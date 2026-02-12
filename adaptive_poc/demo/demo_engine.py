"""
Demo Engine — step-through wrapper for the adaptive labelling simulation.

Provides fine-grained control over the simulation for the interactive demo,
exposing intermediate state at each stage of the workflow.
"""

from __future__ import annotations

import random
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from adaptive_poc.models import (
    BrandOverlays,
    GateDecision,
    PassMetrics,
    PipelineResult,
    ReviewQueue,
)
from adaptive_poc.overlays.manager import OverlayManager
from adaptive_poc.gates.category_gate import CategoryGate
from adaptive_poc.gates.attribute_gate import AttributeGate
from adaptive_poc.gates.conflict_detector import ConflictDetector
from adaptive_poc.simulation.review_queue import ReviewQueueGenerator
from adaptive_poc.simulation.scoring import ScoringEngine


class DemoEngine:
    """
    Step-through simulation engine for the interactive demo.

    Unlike SimulationOrchestrator which runs all passes automatically,
    DemoEngine exposes each stage individually so the UI can pause,
    display results, collect user input, and then continue.
    """

    def __init__(
        self,
        products: List[Dict[str, Any]],
        ontology: Dict[str, Any],
        brand: str,
        brand_dna: Optional[Dict[str, Any]] = None,
        overlay_dir: Optional[str] = None,
        seed: int = 42,
    ):
        self.all_products = products
        self.ontology = ontology
        self.brand = brand
        self.rng = random.Random(seed)

        # Use temp dir for overlays so demo doesn't pollute project data
        if overlay_dir is None:
            self._tmp_dir = tempfile.mkdtemp(prefix="adaptive_demo_")
            overlay_dir = self._tmp_dir
        else:
            self._tmp_dir = None

        # Components
        self.overlay_manager = OverlayManager(overlay_dir)
        self.overlay_manager.load_brand(brand)
        self.category_gate = CategoryGate(ontology, self.overlay_manager)
        self.attribute_gate = AttributeGate(ontology, self.overlay_manager)
        self.conflict_detector = ConflictDetector(brand_dna)
        self.queue_generator = ReviewQueueGenerator()
        self.scoring_engine = ScoringEngine()

        # Build ontology lookup for attribute values
        self.ontology_lookup = self._build_ontology_lookup(ontology)

        # State
        self._corrected_products: Dict[str, Dict[str, Any]] = {}
        self._category_patterns: Dict[Tuple[str, str], int] = {}
        self._attribute_patterns: Dict[Tuple[str, str, str, str], int] = {}
        self._pass_metrics: List[PassMetrics] = []
        self._all_results: Dict[int, List[PipelineResult]] = {}
        self._overlay_applications: List[Dict[str, Any]] = []

        # Create batches
        self._batches = self._create_batches()

    def _build_ontology_lookup(self, ontology: Dict) -> Dict[str, Dict]:
        """Build category → {required_attrs, optional_attrs, all_attrs} lookup."""
        lookup = {}
        for cat in ontology.get("garment_categories", []):
            name = cat.get("name", "")
            required = set(cat.get("attributes_required", []))
            optional = set(cat.get("attributes_optional", []))
            lookup[name] = {
                "id": cat.get("id", ""),
                "required_attrs": required,
                "optional_attrs": optional,
                "all_attrs": required | optional,
            }
        return lookup

    def _create_batches(self) -> List[List[Dict[str, Any]]]:
        """Split products into batches: 60% initial, then ~10% each."""
        shuffled = list(self.all_products)
        self.rng.shuffle(shuffled)
        initial_size = max(1, int(len(shuffled) * 0.6))
        batches = [shuffled[:initial_size]]
        remaining = shuffled[initial_size:]
        if remaining:
            batch_size = max(1, len(remaining) // 4)
            for i in range(0, len(remaining), batch_size):
                batch = remaining[i:i + batch_size]
                if batch:
                    batches.append(batch)
        return batches

    @property
    def batches(self) -> List[List[Dict[str, Any]]]:
        return self._batches

    @property
    def initial_batch(self) -> List[Dict[str, Any]]:
        return self._batches[0] if self._batches else []

    @property
    def pass_metrics(self) -> List[PassMetrics]:
        return self._pass_metrics

    @property
    def corrected_count(self) -> int:
        return len(self._corrected_products)

    def get_ontology_values(self, category: str, attribute: str) -> List[str]:
        """Get allowed values for an attribute from the ontology."""
        # Search through ontology attributes section
        attrs = self.ontology.get("attributes", {})
        if attribute in attrs:
            return attrs[attribute].get("values", [])
        # Fallback: search garment_categories for attribute definitions
        return []

    def get_category_names(self) -> List[str]:
        """Get all valid category names from ontology."""
        return [cat.get("name", "") for cat in self.ontology.get("garment_categories", [])]

    # =========================================================================
    # STAGE 2: VLM Baseline
    # =========================================================================

    def run_vlm_baseline(self) -> Tuple[List[PipelineResult], PassMetrics]:
        """
        Process initial batch through gates using VLM predictions only.
        No corrections applied yet — this is the raw baseline.
        """
        results = []
        for product in self.initial_batch:
            result = self._process_product(product)
            results.append(result)

        self._all_results[0] = results  # Pass 0 = baseline

        # Score
        overlays = self.overlay_manager.get_brand(self.brand)
        queue = self.queue_generator.generate(results, pass_number=0)
        metrics = self.scoring_engine.score_pass(
            pass_number=0,
            pipeline_results=results,
            review_queue=queue,
            overlays=overlays,
        )
        metrics.total_products = len(results)
        metrics.review_rate = 100.0  # Everything needs review initially

        self._pass_metrics.append(metrics)
        return results, metrics

    # =========================================================================
    # STAGE 3: Category Corrections
    # =========================================================================

    def apply_category_corrections(
        self, corrections: Dict[str, str]
    ) -> int:
        """
        Apply category corrections from the UI.

        Args:
            corrections: {product_id: corrected_category}

        Returns:
            Number of corrections applied.
        """
        count = 0
        for product_id, correct_category in corrections.items():
            product = self._find_product(product_id)
            if not product:
                continue

            vlm_category = product.get("vlm_category", "")
            if vlm_category.lower() != correct_category.lower():
                # Learn the pattern
                cat_key = (vlm_category.lower(), correct_category.lower())
                self._category_patterns[cat_key] = (
                    self._category_patterns.get(cat_key, 0) + 1
                )

            # Store full correction (category + original VLM attributes for now)
            if product_id not in self._corrected_products:
                self._corrected_products[product_id] = {
                    "category": correct_category,
                    "attributes": dict(product.get("vlm_attributes", {})),
                }
            else:
                self._corrected_products[product_id]["category"] = correct_category

            count += 1

        return count

    # =========================================================================
    # STAGE 4: Attribute Review & First Pass
    # =========================================================================

    def apply_attribute_corrections(
        self, corrections: Dict[str, Dict[str, str]]
    ) -> int:
        """
        Apply attribute corrections from the UI.

        Args:
            corrections: {product_id: {attribute_name: corrected_value}}

        Returns:
            Number of attribute corrections applied.
        """
        count = 0
        for product_id, attr_corrections in corrections.items():
            product = self._find_product(product_id)
            if not product:
                continue

            gt = product.get("ground_truth", {})
            gt_category = gt.get("category", "")

            if product_id not in self._corrected_products:
                self._corrected_products[product_id] = {
                    "category": product.get("vlm_category", ""),
                    "attributes": dict(product.get("vlm_attributes", {})),
                }

            for attr_name, correct_value in attr_corrections.items():
                old_value = self._corrected_products[product_id]["attributes"].get(attr_name, "")
                self._corrected_products[product_id]["attributes"][attr_name] = correct_value

                if str(old_value).lower() != str(correct_value).lower():
                    attr_key = (
                        gt_category.lower(), attr_name,
                        str(old_value).lower(), str(correct_value).lower(),
                    )
                    self._attribute_patterns[attr_key] = (
                        self._attribute_patterns.get(attr_key, 0) + 1
                    )
                    count += 1

        return count

    def run_corrected_pass(self, pass_number: int = 1) -> Tuple[List[PipelineResult], PassMetrics]:
        """
        Re-score all products with corrections applied.
        Generate overlays from learned patterns.
        """
        # Generate overlays from patterns
        overlay_count = self._generate_overlays(pass_number)

        # Build results for all products
        results = []
        products_needing_review = 0

        for product in self.initial_batch:
            pid = product.get("product_id", "")
            if pid in self._corrected_products:
                result = self._build_corrected_result(product)
            else:
                result = self._process_product(product)
                products_needing_review += 1
            results.append(result)

        self._all_results[pass_number] = results

        overlays = self.overlay_manager.get_brand(self.brand)
        queue = self.queue_generator.generate(
            [r for r in results if r.product_id not in self._corrected_products],
            pass_number=pass_number,
        )
        metrics = self.scoring_engine.score_pass(
            pass_number=pass_number,
            pipeline_results=results,
            review_queue=queue,
            overlays=overlays,
        )
        metrics.total_products = len(results)
        metrics.corrected_products = len(self._corrected_products)
        metrics.products_needing_review = products_needing_review
        metrics.review_rate = (
            products_needing_review / len(results) * 100
        ) if results else 0.0
        metrics.overlay_entries_new = overlay_count

        self._pass_metrics.append(metrics)
        return results, metrics

    # =========================================================================
    # STAGE 5: Incremental Batches
    # =========================================================================

    def run_incremental_batch(
        self, pass_number: int
    ) -> Tuple[List[PipelineResult], PassMetrics, List[Dict]]:
        """
        Process the next batch of new products.

        Returns:
            (results_for_all_cumulative, metrics, overlay_applications)
        """
        batch_idx = pass_number - 1
        if batch_idx >= len(self._batches):
            return [], PassMetrics(pass_number=pass_number), []

        new_batch = self._batches[batch_idx]
        overlay_applications = []

        # Generate new overlays from accumulated patterns
        overlay_count = self._generate_overlays(pass_number)

        # Process new products
        new_results = []
        for product in new_batch:
            pid = product.get("product_id", "")
            result = self._process_product(product)
            new_results.append(result)

            # Track overlay applications for display
            for gate_result in result.gate_results:
                for override in gate_result.overrides:
                    overlay_applications.append({
                        "product_id": pid,
                        "product_title": product.get("title", ""),
                        "gate": gate_result.gate_name,
                        **override,
                    })

        # Auto-correct new products using ground truth (simulating stylist)
        for product in new_batch:
            pid = product.get("product_id", "")
            gt = product.get("ground_truth", {})
            gt_category = gt.get("category", "")
            gt_attrs = gt.get("attributes", {})

            # Find the result to check if correction needed
            result = next((r for r in new_results if r.product_id == pid), None)
            if result and not result.category_correct:
                # Stylist corrects
                self._corrected_products[pid] = {
                    "category": gt_category,
                    "attributes": dict(result.final_attributes),
                }
                for attr, gt_val in gt_attrs.items():
                    self._corrected_products[pid]["attributes"][attr] = gt_val

                # Learn patterns
                if result.final_category.lower() != gt_category.lower() and gt_category:
                    cat_key = (result.final_category.lower(), gt_category.lower())
                    self._category_patterns[cat_key] = self._category_patterns.get(cat_key, 0) + 1
            elif result:
                # Category correct, but check attributes
                needs_attr_fix = False
                for attr, gt_val in gt_attrs.items():
                    vlm_val = result.final_attributes.get(attr, "")
                    if str(vlm_val).lower() != str(gt_val).lower():
                        needs_attr_fix = True
                        break

                if needs_attr_fix:
                    self._corrected_products[pid] = {
                        "category": gt_category if gt_category else result.final_category,
                        "attributes": dict(result.final_attributes),
                    }
                    for attr, gt_val in gt_attrs.items():
                        self._corrected_products[pid]["attributes"][attr] = gt_val

        # Build cumulative results
        all_products_so_far = []
        for i in range(batch_idx + 1):
            if i < len(self._batches):
                all_products_so_far.extend(self._batches[i])

        all_results = []
        products_needing_review = 0
        for product in all_products_so_far:
            pid = product.get("product_id", "")
            if pid in self._corrected_products:
                all_results.append(self._build_corrected_result(product))
            else:
                result = self._process_product(product)
                all_results.append(result)
                products_needing_review += 1

        self._all_results[pass_number] = all_results

        overlays = self.overlay_manager.get_brand(self.brand)
        queue = self.queue_generator.generate(
            [r for r in all_results if r.product_id not in self._corrected_products],
            pass_number=pass_number,
        )
        metrics = self.scoring_engine.score_pass(
            pass_number=pass_number,
            pipeline_results=all_results,
            review_queue=queue,
            overlays=overlays,
        )
        metrics.total_products = len(all_results)
        metrics.new_products = len(new_batch)
        metrics.corrected_products = len(self._corrected_products)
        metrics.products_needing_review = products_needing_review
        metrics.review_rate = (
            products_needing_review / len(all_results) * 100
        ) if all_results else 0.0

        self._pass_metrics.append(metrics)
        return all_results, metrics, overlay_applications

    # =========================================================================
    # OVERLAY / SUMMARY
    # =========================================================================

    def get_overlay_summary(self) -> Dict[str, Any]:
        """Get current overlay state for display."""
        overlays = self.overlay_manager.get_brand(self.brand)
        return {
            "version": overlays.version,
            "total_entries": overlays.total_entries,
            "category_overrides": [
                {"brand_term": o.brand_term, "canonical": o.canonical_category,
                 "pass": o.source_pass}
                for o in overlays.category_overrides
            ],
            "attribute_overrides": [
                {"category": o.category, "attribute": o.attribute,
                 "wrong": o.wrong_value, "correct": o.correct_value, "pass": o.source_pass}
                for o in overlays.attribute_overrides
            ],
            "value_exceptions": [
                {"attribute": o.attribute, "blocked": o.blocked_value,
                 "fallback": o.fallback_value, "pass": o.source_pass}
                for o in overlays.value_exceptions
            ],
            "language_mappings": [
                {"brand_term": o.brand_term, "canonical": o.canonical_value,
                 "attribute": o.attribute, "pass": o.source_pass}
                for o in overlays.language_mappings
            ],
            "change_log": overlays.change_log[-10:],  # Last 10 entries
        }

    def get_improvement_curve(self) -> List[Dict[str, Any]]:
        """Get pass-by-pass metrics for charting."""
        return self.scoring_engine.compare_passes(self._pass_metrics)

    # =========================================================================
    # INTERNAL
    # =========================================================================

    def _find_product(self, product_id: str) -> Optional[Dict[str, Any]]:
        for p in self.all_products:
            if p.get("product_id") == product_id:
                return p
        return None

    def _process_product(self, product: Dict[str, Any]) -> PipelineResult:
        """Process a product through all gates (VLM → category → attribute → conflict)."""
        product_id = product.get("product_id", "unknown")
        brand = product.get("brand", self.brand)
        gt = product.get("ground_truth", {})
        gt_category = gt.get("category", "")
        gt_attrs = gt.get("attributes", {})

        vlm_category = product.get("vlm_category", product.get("category", ""))
        vlm_confidence = product.get("vlm_confidence", product.get("confidence", 0.7))
        vlm_attrs = dict(product.get("vlm_attributes", {}))
        vlm_confs = dict(product.get("vlm_confidences", {}))
        if not vlm_confs:
            vlm_confs = {a: vlm_confidence for a in vlm_attrs}

        # Gate 1: Category
        cat_result = self.category_gate.process(product, brand)
        if cat_result.overrides:
            final_category = cat_result.overrides[0].get("override", vlm_category)
        else:
            final_category = vlm_category
        cat_confidence = cat_result.confidence_adjustments.get("category", vlm_confidence)
        category_correct = final_category.lower().strip() == gt_category.lower().strip()

        # Gate 2: Attributes
        product_for_attrs = dict(product)
        product_for_attrs["vlm_attributes"] = vlm_attrs
        product_for_attrs["vlm_confidences"] = vlm_confs
        attr_result = self.attribute_gate.process(product_for_attrs, brand, final_category, cat_confidence)

        final_attrs = dict(vlm_attrs)
        final_confs = dict(vlm_confs)
        for attr_name, decision in attr_result.decisions.items():
            if decision == GateDecision.REJECT:
                final_attrs.pop(attr_name, None)
                final_confs.pop(attr_name, None)
        for override in attr_result.overrides:
            attr_name = override.get("field", override.get("attribute", ""))
            new_val = override.get("override", override.get("new_value"))
            if new_val is None:
                final_attrs.pop(attr_name, None)
                final_confs.pop(attr_name, None)
            else:
                final_attrs[attr_name] = new_val
        for attr, adj in attr_result.confidence_adjustments.items():
            if attr in final_confs:
                final_confs[attr] = min(max(final_confs[attr] + adj, 0.0), 1.0)

        # Gate 3: Conflicts
        conflict_result = self.conflict_detector.process(
            product, brand, final_category, final_attrs, final_confs
        )

        return PipelineResult(
            product_id=product_id,
            brand=brand,
            original_category=vlm_category,
            final_category=final_category,
            category_confidence=cat_confidence,
            category_correct=category_correct,
            original_attributes=vlm_attrs,
            final_attributes=final_attrs,
            original_confidences=vlm_confs,
            final_confidences=final_confs,
            gate_results=[cat_result, attr_result, conflict_result],
            ground_truth_category=gt_category,
            ground_truth_attributes=gt_attrs,
        )

    def _build_corrected_result(self, product: Dict[str, Any]) -> PipelineResult:
        """Build a PipelineResult from stored corrections."""
        pid = product.get("product_id", "unknown")
        corrections = self._corrected_products[pid]
        gt = product.get("ground_truth", {})
        return PipelineResult(
            product_id=pid,
            brand=product.get("brand", self.brand),
            original_category=product.get("vlm_category", ""),
            final_category=corrections["category"],
            category_confidence=1.0,
            category_correct=(
                corrections["category"].lower().strip()
                == gt.get("category", "").lower().strip()
            ),
            original_attributes=dict(product.get("vlm_attributes", {})),
            final_attributes=dict(corrections["attributes"]),
            original_confidences=dict(product.get("vlm_confidences", {})),
            final_confidences={a: 1.0 for a in corrections["attributes"]},
            gate_results=[],
            ground_truth_category=gt.get("category", ""),
            ground_truth_attributes=gt.get("attributes", {}),
        )

    def _generate_overlays(self, pass_number: int) -> int:
        """Generate overlays from accumulated patterns."""
        overlay_count = 0
        min_occurrences = 3

        for (vlm_cat, gt_cat), count in self._category_patterns.items():
            if count >= min_occurrences:
                same_source = {
                    gt for (vlm, gt), c in self._category_patterns.items()
                    if vlm == vlm_cat and c >= min_occurrences
                }
                if len(same_source) == 1:
                    generated = self.overlay_manager.generate_overlays_from_correction(
                        brand=self.brand,
                        product_id=f"pattern_{count}",
                        pass_number=pass_number,
                        correction_type="category",
                        wrong_value=vlm_cat,
                        correct_value=gt_cat,
                    )
                    overlay_count += len(generated)

        for (cat, attr, wrong, correct), count in self._attribute_patterns.items():
            if count >= min_occurrences:
                same_source = {
                    corr for (c, a, w, corr), cnt in self._attribute_patterns.items()
                    if c == cat and a == attr and w == wrong and cnt >= min_occurrences
                }
                if len(same_source) == 1:
                    generated = self.overlay_manager.generate_overlays_from_correction(
                        brand=self.brand,
                        product_id=f"pattern_{count}",
                        pass_number=pass_number,
                        correction_type="attribute",
                        category=cat,
                        attribute=attr,
                        wrong_value=wrong,
                        correct_value=correct,
                    )
                    overlay_count += len(generated)

        return overlay_count
