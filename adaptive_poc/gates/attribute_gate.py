"""
Attribute Gate — validates and filters product attributes through ontology
and overlay constraints.

For each VLM-predicted attribute the gate checks:

1. **Ontology validity** -- is the attribute allowed for this garment
   category (required or optional)?
2. **Overlay application** -- brand-specific attribute overrides, language
   mappings, and value exceptions are applied via the overlay manager.
3. **Confidence scoring** -- low-confidence attributes are flagged for
   stylist review at the appropriate priority level.

Attributes that are not valid for the category are rejected.  Attributes
whose values are corrected by overlays are marked as overrides.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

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

CONFIDENCE_ACCEPT = 0.7
"""Attributes at or above this confidence are accepted without review."""

CONFIDENCE_MEDIUM = 0.5
"""Attributes between MEDIUM and ACCEPT are flagged at medium priority."""

# Below CONFIDENCE_MEDIUM -> flagged at high priority.


class AttributeGate:
    """Validate attributes against ontology and apply overlay corrections.

    The gate works per-attribute: each attribute on the product is
    independently evaluated against the ontology for the resolved category,
    then passed through the overlay pipeline for brand-specific corrections.

    Parameters
    ----------
    ontology : dict
        The full ontology dictionary (parsed from ``ontology_complete.yaml``).
        Must contain a ``garment_categories`` key, each entry having
        ``id``, ``name``, ``attributes_required``, and ``attributes_optional``.
    overlay_manager : OverlayManager
        The overlay manager instance for applying brand-specific attribute
        overrides, language mappings, and value exceptions.
    """

    def __init__(self, ontology: dict, overlay_manager: OverlayManager):
        self._ontology = ontology
        self._overlay_manager = overlay_manager

        # Pre-build per-category attribute sets (keyed by lower-cased id
        # AND lower-cased name so lookups are flexible).
        self._required_attrs: Dict[str, Set[str]] = {}
        self._optional_attrs: Dict[str, Set[str]] = {}
        self._all_valid_attrs: Dict[str, Set[str]] = {}

        for cat in ontology.get("garment_categories", []):
            required = set(cat.get("attributes_required", []))
            optional = set(cat.get("attributes_optional", []))
            all_valid = required | optional

            cat_id = cat.get("id", "").lower()
            cat_name = cat.get("name", "").lower()

            for key in (cat_id, cat_name):
                if key:
                    self._required_attrs[key] = required
                    self._optional_attrs[key] = optional
                    self._all_valid_attrs[key] = all_valid

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process(
        self,
        product: dict,
        brand: str,
        category: str,
        confidence: float,
    ) -> GateResult:
        """Process a product's attributes through the attribute gate.

        Parameters
        ----------
        product : dict
            Product data dictionary.  Expected keys:

            * ``product_id`` -- unique identifier
            * ``vlm_attributes`` -- dict of attribute name -> value
            * ``vlm_confidences`` -- optional dict of attribute name -> float
            * ``ground_truth`` -- optional dict with ``attributes`` sub-dict

        brand : str
            Brand slug used for overlay lookups.
        category : str
            The resolved category (after the category gate).
        confidence : float
            Overall category confidence from the category gate.  Used to
            modulate attribute-level confidence when the category itself
            is uncertain.

        Returns
        -------
        GateResult
            Per-attribute decisions and confidence adjustments.
        """
        product_id = product.get("product_id", "unknown")
        result = GateResult(gate_name="attribute_gate", product_id=product_id)

        vlm_attrs: Dict[str, Any] = dict(
            product.get("vlm_attributes", {})
        )
        vlm_confs: Dict[str, float] = dict(
            product.get("vlm_confidences", {})
        )

        if not vlm_attrs:
            result.notes.append("No VLM attributes present on product")
            return result

        # ----- 1. Ontology gating ------------------------------------
        valid_attrs = self._get_valid_attributes(category)
        gated_attrs, gated_confs, gating_notes = self._apply_ontology_gating(
            vlm_attrs, vlm_confs, valid_attrs, category,
        )
        result.notes.extend(gating_notes)

        # Record rejections for attributes removed by ontology gating
        for attr_name in vlm_attrs:
            if attr_name not in gated_attrs:
                result.decisions[attr_name] = GateDecision.REJECT
                result.confidence_adjustments[attr_name] = 0.0

        # ----- 2. Apply overlay attribute overrides -------------------
        final_attrs, final_confs, overlay_notes = (
            self._overlay_manager.apply_attribute_overlays(
                brand=brand,
                category=category,
                attributes=gated_attrs,
                confidences=gated_confs,
            )
        )
        result.notes.extend(overlay_notes)

        # Record overrides for attributes whose values changed
        for attr_name in final_attrs:
            if attr_name in gated_attrs:
                old_val = gated_attrs[attr_name]
                new_val = final_attrs[attr_name]
                if str(old_val).lower() != str(new_val).lower():
                    result.decisions[attr_name] = GateDecision.OVERRIDE
                    result.overrides.append({
                        "field": attr_name,
                        "original": old_val,
                        "override": new_val,
                        "reason": "brand overlay",
                    })

        # ----- 3. Confidence scoring & flagging -----------------------
        for attr_name, attr_value in final_attrs.items():
            # Skip attributes already decided (rejected or overridden)
            if attr_name in result.decisions:
                continue

            attr_conf = final_confs.get(attr_name, 0.5)

            # Modulate by category confidence -- if the category is
            # uncertain, attribute confidence is further dampened.
            effective_conf = attr_conf * min(confidence + 0.3, 1.0)
            effective_conf = min(effective_conf, 1.0)

            result.confidence_adjustments[attr_name] = effective_conf

            if effective_conf >= CONFIDENCE_ACCEPT:
                result.decisions[attr_name] = GateDecision.ACCEPT
            elif effective_conf >= CONFIDENCE_MEDIUM:
                result.decisions[attr_name] = GateDecision.FLAG
                result.notes.append(
                    f"Attribute '{attr_name}' medium confidence "
                    f"({effective_conf:.2f}) -- flagged"
                )
            else:
                result.decisions[attr_name] = GateDecision.FLAG
                result.notes.append(
                    f"Attribute '{attr_name}' low confidence "
                    f"({effective_conf:.2f}) -- flagged"
                )

        return result

    # ------------------------------------------------------------------
    # Review item factory
    # ------------------------------------------------------------------

    def build_review_items(
        self,
        product: dict,
        brand: str,
        category: str,
        gate_result: GateResult,
        final_attrs: Dict[str, Any],
        final_confs: Dict[str, float],
    ) -> List[ReviewItem]:
        """Build review queue items for flagged attributes.

        Parameters
        ----------
        product : dict
            Original product data.
        brand : str
            Brand slug.
        category : str
            The resolved category.
        gate_result : GateResult
            Result from :meth:`process`.
        final_attrs : dict
            The post-overlay attribute values.
        final_confs : dict
            The post-overlay confidence values.

        Returns
        -------
        list[ReviewItem]
            Zero or more review items, sorted by priority.
        """
        items: List[ReviewItem] = []
        product_id = product.get("product_id", "unknown")
        gt = product.get("ground_truth", {})
        gt_attrs = gt.get("attributes", {}) if isinstance(gt, dict) else {}

        for attr_name, decision in gate_result.decisions.items():
            if decision != GateDecision.FLAG:
                continue

            # Skip meta-decisions that aren't real attributes
            if attr_name in ("category_correct", "category_confidence",
                             "category_ontology", "category"):
                continue

            attr_conf = gate_result.confidence_adjustments.get(attr_name, 0.0)
            current_value = final_attrs.get(attr_name)
            gt_value = gt_attrs.get(attr_name)

            # Determine priority based on confidence
            if attr_conf < CONFIDENCE_MEDIUM:
                priority = ReviewPriority.HIGH
            else:
                priority = ReviewPriority.MEDIUM

            items.append(ReviewItem(
                product_id=product_id,
                brand=brand,
                priority=priority,
                review_type="attribute",
                current_value=current_value,
                suggested_value=None,
                ground_truth_value=gt_value,
                attribute_name=attr_name,
                category=category,
                confidence=attr_conf,
                context={
                    "gate": "attribute_gate",
                    "reason": (
                        "low_confidence"
                        if attr_conf < CONFIDENCE_MEDIUM
                        else "medium_confidence"
                    ),
                },
            ))

        # Sort by priority then by ascending confidence
        priority_order = {
            ReviewPriority.CRITICAL: 0,
            ReviewPriority.HIGH: 1,
            ReviewPriority.MEDIUM: 2,
            ReviewPriority.LOW: 3,
        }
        items.sort(key=lambda r: (priority_order.get(r.priority, 99), r.confidence))

        return items

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_valid_attributes(self, category: str) -> Set[str]:
        """Return the set of valid attribute names for *category*.

        Falls back to an empty set if the category is unknown.
        """
        cat_lower = category.lower()
        return self._all_valid_attrs.get(cat_lower, set())

    def _get_required_attributes(self, category: str) -> Set[str]:
        """Return the set of required attribute names for *category*."""
        return self._required_attrs.get(category.lower(), set())

    def _apply_ontology_gating(
        self,
        attrs: Dict[str, Any],
        confs: Dict[str, float],
        valid_attrs: Set[str],
        category: str,
    ) -> Tuple[Dict[str, Any], Dict[str, float], List[str]]:
        """Remove attributes that are not valid for the category.

        Returns
        -------
        tuple
            (gated_attrs, gated_confs, notes)
        """
        gated_attrs: Dict[str, Any] = {}
        gated_confs: Dict[str, float] = {}
        notes: List[str] = []

        if not valid_attrs:
            # Unknown category -- pass everything through rather than
            # rejecting blindly.  The category gate will have flagged it.
            notes.append(
                f"No ontology entry for category '{category}' -- "
                "passing all attributes through"
            )
            return dict(attrs), dict(confs), notes

        for attr_name, attr_value in attrs.items():
            if attr_name in valid_attrs:
                gated_attrs[attr_name] = attr_value
                gated_confs[attr_name] = confs.get(attr_name, 0.5)
            else:
                notes.append(
                    f"Attribute '{attr_name}' rejected: not valid "
                    f"for category '{category}'"
                )

        return gated_attrs, gated_confs, notes
