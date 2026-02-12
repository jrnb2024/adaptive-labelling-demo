"""
Category Gate — classifies products and applies category overlay constraints.

In the simulation, the VLM category prediction is pre-computed and stored
on the product dict.  This gate validates the prediction against the
ontology, applies brand-specific category overrides via the overlay
manager, and flags low-confidence or incorrect categories for stylist
review.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

from adaptive_poc.models import (
    GateDecision,
    GateResult,
    ReviewItem,
    ReviewPriority,
)
from adaptive_poc.overlays.manager import OverlayManager


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CATEGORY_CONFIDENCE_THRESHOLD = 0.6
"""Categories scoring below this are flagged for review."""

ONTOLOGY_MATCH_BOOST = 0.1
"""Confidence boost when the predicted category exists in the ontology."""


class CategoryGate:
    """Validate and optionally override product category predictions.

    The gate performs three checks in sequence:

    1. **Overlay check** -- brand-specific category overrides may remap the
       VLM prediction to the canonical ontology term (e.g. "overshirt" ->
       "shirts").
    2. **Ontology validation** -- the (possibly overridden) category is
       compared against the ontology's ``garment_categories`` list.  A
       category that exists in the ontology receives a small confidence
       boost; one that does *not* exist is flagged.
    3. **Ground-truth comparison** (simulation only) -- if ground truth is
       available on the product, the gate records whether the final
       category matches.

    Parameters
    ----------
    ontology : dict
        The full ontology dictionary (parsed from ``ontology_complete.yaml``).
        Must contain a ``garment_categories`` key with a list of category
        dicts, each having at least ``id`` and ``name`` keys.
    overlay_manager : OverlayManager
        The overlay manager instance used for applying brand-specific
        category overrides.
    """

    def __init__(self, ontology: dict, overlay_manager: OverlayManager):
        self._ontology = ontology
        self._overlay_manager = overlay_manager

        # Pre-build a lookup of valid category identifiers (lower-cased)
        # for fast ontology validation.
        self._valid_categories: Set[str] = set()
        self._category_name_to_id: Dict[str, str] = {}
        for cat in ontology.get("garment_categories", []):
            cat_id = cat.get("id", "").lower()
            cat_name = cat.get("name", "").lower()
            if cat_id:
                self._valid_categories.add(cat_id)
                self._category_name_to_id[cat_id] = cat_id
            if cat_name:
                self._valid_categories.add(cat_name)
                self._category_name_to_id[cat_name] = cat_id

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process(self, product: dict, brand: str) -> GateResult:
        """Process a product through the category gate.

        Parameters
        ----------
        product : dict
            Product data dictionary.  Expected keys:

            * ``product_id`` -- unique product identifier
            * ``vlm_category`` or ``category`` -- the VLM-predicted category
            * ``vlm_category_confidence`` -- optional float (0-1)
            * ``title`` -- optional product title (used by overlay matching)
            * ``ground_truth`` -- optional dict with ``category`` key

        brand : str
            Brand slug used for overlay lookups.

        Returns
        -------
        GateResult
            Gate result with decisions, confidence adjustments, and notes.
        """
        product_id = product.get("product_id", "unknown")
        result = GateResult(gate_name="category_gate", product_id=product_id)

        # ----- 1. Read VLM prediction ---------------------------------
        vlm_category = (
            product.get("vlm_category")
            or product.get("category", "")
        )
        raw_confidence = float(
            product.get("vlm_category_confidence", 0.5)
        )
        product_title = product.get("title", "")

        result.notes.append(
            f"VLM predicted category: '{vlm_category}' "
            f"(confidence={raw_confidence:.2f})"
        )

        # ----- 2. Apply overlay category overrides --------------------
        final_category, conf_adj, overlay_notes = (
            self._overlay_manager.apply_category_overlays(
                brand=brand,
                vlm_category=vlm_category,
                product_title=product_title,
            )
        )
        result.notes.extend(overlay_notes)

        overlay_applied = final_category.lower() != vlm_category.lower()
        if overlay_applied:
            result.decisions["category_overlay"] = GateDecision.OVERRIDE
            result.overrides.append({
                "field": "category",
                "original": vlm_category,
                "override": final_category,
                "reason": "brand overlay",
            })

        # Adjust confidence from overlay
        adjusted_confidence = min(raw_confidence + conf_adj, 1.0)

        # ----- 3. Score against ontology ------------------------------
        ontology_valid = self._is_valid_ontology_category(final_category)
        if ontology_valid:
            adjusted_confidence = min(
                adjusted_confidence + ONTOLOGY_MATCH_BOOST, 1.0
            )
            result.notes.append(
                f"Category '{final_category}' is valid in ontology"
            )
        else:
            result.notes.append(
                f"Category '{final_category}' NOT found in ontology"
            )

        result.confidence_adjustments["category"] = adjusted_confidence

        # ----- 4. Compare to ground truth (simulation) ----------------
        gt = product.get("ground_truth", {})
        gt_category = gt.get("category", "") if isinstance(gt, dict) else ""
        category_correct = False

        if gt_category:
            category_correct = self._categories_match(
                final_category, gt_category
            )
            if category_correct:
                result.notes.append(
                    f"Category matches ground truth: '{gt_category}'"
                )
            else:
                result.notes.append(
                    f"Category MISMATCH: predicted='{final_category}', "
                    f"ground_truth='{gt_category}'"
                )

        # Store correctness on the result for downstream consumption
        result.decisions["category_correct"] = (
            GateDecision.ACCEPT if category_correct else GateDecision.FLAG
        )

        # ----- 5. Flag low-confidence / wrong categories for review ---
        if adjusted_confidence < CATEGORY_CONFIDENCE_THRESHOLD:
            result.decisions["category_confidence"] = GateDecision.FLAG
            result.notes.append(
                f"Low confidence ({adjusted_confidence:.2f} < "
                f"{CATEGORY_CONFIDENCE_THRESHOLD}) -- flagged for review"
            )

        if not ontology_valid:
            result.decisions["category_ontology"] = GateDecision.FLAG
            result.notes.append(
                "Unknown category flagged for review"
            )

        # Final category decision
        if (
            adjusted_confidence >= CATEGORY_CONFIDENCE_THRESHOLD
            and ontology_valid
        ):
            result.decisions["category"] = GateDecision.ACCEPT
        else:
            result.decisions["category"] = GateDecision.FLAG

        return result

    # ------------------------------------------------------------------
    # Review item factory
    # ------------------------------------------------------------------

    def build_review_items(
        self,
        product: dict,
        brand: str,
        gate_result: GateResult,
    ) -> List[ReviewItem]:
        """Build review queue items from gate results that need attention.

        Parameters
        ----------
        product : dict
            The original product data.
        brand : str
            Brand slug.
        gate_result : GateResult
            The result returned by :meth:`process`.

        Returns
        -------
        list[ReviewItem]
            Zero or more review items, sorted by priority.
        """
        items: List[ReviewItem] = []
        product_id = product.get("product_id", "unknown")
        vlm_category = (
            product.get("vlm_category") or product.get("category", "")
        )
        gt = product.get("ground_truth", {})
        gt_category = gt.get("category", "") if isinstance(gt, dict) else ""
        confidence = gate_result.confidence_adjustments.get("category", 0.5)

        # Wrong category -> critical review
        cat_correct_decision = gate_result.decisions.get("category_correct")
        if cat_correct_decision == GateDecision.FLAG and gt_category:
            items.append(ReviewItem(
                product_id=product_id,
                brand=brand,
                priority=ReviewPriority.CRITICAL,
                review_type="category",
                current_value=vlm_category,
                suggested_value=None,
                ground_truth_value=gt_category,
                category=vlm_category,
                confidence=confidence,
                context={"gate": "category_gate", "reason": "wrong_category"},
            ))

        # Low confidence -> high review
        elif gate_result.decisions.get("category_confidence") == GateDecision.FLAG:
            items.append(ReviewItem(
                product_id=product_id,
                brand=brand,
                priority=ReviewPriority.HIGH,
                review_type="category",
                current_value=vlm_category,
                suggested_value=None,
                ground_truth_value=gt_category or None,
                category=vlm_category,
                confidence=confidence,
                context={"gate": "category_gate", "reason": "low_confidence"},
            ))

        # Unknown ontology category -> high review
        elif gate_result.decisions.get("category_ontology") == GateDecision.FLAG:
            items.append(ReviewItem(
                product_id=product_id,
                brand=brand,
                priority=ReviewPriority.HIGH,
                review_type="category",
                current_value=vlm_category,
                suggested_value=None,
                ground_truth_value=gt_category or None,
                category=vlm_category,
                confidence=confidence,
                context={
                    "gate": "category_gate",
                    "reason": "unknown_ontology_category",
                },
            ))

        return items

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _is_valid_ontology_category(self, category: str) -> bool:
        """Return True if *category* maps to a known ontology entry."""
        return category.lower() in self._valid_categories

    def _categories_match(self, predicted: str, ground_truth: str) -> bool:
        """Case-insensitive comparison, also matching id <-> name aliases."""
        pred_lower = predicted.lower()
        gt_lower = ground_truth.lower()

        if pred_lower == gt_lower:
            return True

        # Allow matching by canonical id
        pred_id = self._category_name_to_id.get(pred_lower, pred_lower)
        gt_id = self._category_name_to_id.get(gt_lower, gt_lower)
        return pred_id == gt_id
