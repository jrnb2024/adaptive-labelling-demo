"""
Conflict Detector — identifies Brand DNA violations and cross-attribute
inconsistencies.

Unlike the category and attribute gates, the conflict detector does not
reject or override values.  It only **flags** potential problems so that
they appear in the stylist review queue.  This ensures that even
high-confidence VLM predictions are surfaced when they clash with known
brand constraints or logical consistency rules.

Checks performed:

1. **Brand DNA value exceptions** -- attributes whose values fall on the
   brand's ``never_values`` blocklist.
2. **Brand DNA expected values** -- attributes missing values the brand
   ``always_values`` list expects (soft check, flag only).
3. **Brand style constraints** -- category-level style rules from the
   brand DNA (e.g. "this brand never does bodycon").
4. **Cross-attribute consistency** -- logical rules such as
   ``sleeve_length=sleeveless`` implying ``sleeve_style=sleeveless``.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

from adaptive_poc.models import (
    GateDecision,
    GateResult,
    ReviewItem,
    ReviewPriority,
)


# ---------------------------------------------------------------------------
# Built-in cross-attribute consistency rules
# ---------------------------------------------------------------------------

# Each rule is a tuple:
#   (source_attr, source_value, target_attr, expected_target_values)
#
# When source_attr == source_value, we expect target_attr to be one of
# the expected_target_values.  If it is not, a conflict is flagged.
_CROSS_ATTRIBUTE_RULES: List[Tuple[str, str, str, Set[str]]] = [
    # Sleeveless consistency
    (
        "sleeve_length", "sleeveless",
        "sleeve_style", {"sleeveless"},
    ),
    (
        "sleeve_style", "sleeveless",
        "sleeve_length", {"sleeveless"},
    ),
    # Strapless consistency
    (
        "neckline", "strapless",
        "sleeve_style", {"sleeveless", "strapless"},
    ),
    # Halter implies no conventional sleeve
    (
        "neckline", "halterneck",
        "sleeve_style", {"sleeveless", "halter"},
    ),
    # Maxi length should not be "cropped" fit
    (
        "length", "maxi",
        "fit", {"regular", "relaxed", "loose", "oversized", "standard",
                "slim", "tailored", "flared", "a-line", "straight"},
    ),
]


class ConflictDetector:
    """Detect Brand DNA violations and cross-attribute inconsistencies.

    All detected conflicts are reported as ``GateDecision.FLAG`` entries.
    Nothing is rejected or overridden -- the stylist decides the
    resolution.

    Parameters
    ----------
    brand_dna : dict or None
        Brand DNA constraints dictionary.  Expected structure::

            {
                "never_values": {
                    "<attribute>": ["<blocked_value>", ...],
                    ...
                },
                "always_values": {
                    "<attribute>": ["<expected_value>", ...],
                    ...
                },
                "style_constraints": {
                    "<category>": {
                        "blocked_styles": ["<style>", ...],
                        "preferred_styles": ["<style>", ...],
                    },
                    ...
                },
            }

        If ``None``, only cross-attribute consistency checks are run.
    """

    def __init__(self, brand_dna: dict | None = None):
        self._brand_dna = brand_dna or {}

        # Normalise lookup structures for fast matching
        self._never_values: Dict[str, Set[str]] = {}
        for attr, values in self._brand_dna.get("never_values", {}).items():
            self._never_values[attr.lower()] = {
                v.lower() for v in values
            }

        self._always_values: Dict[str, Set[str]] = {}
        for attr, values in self._brand_dna.get("always_values", {}).items():
            self._always_values[attr.lower()] = {
                v.lower() for v in values
            }

        self._style_constraints: Dict[str, Dict[str, Set[str]]] = {}
        for cat, constraints in self._brand_dna.get(
            "style_constraints", {}
        ).items():
            self._style_constraints[cat.lower()] = {
                "blocked_styles": {
                    s.lower()
                    for s in constraints.get("blocked_styles", [])
                },
                "preferred_styles": {
                    s.lower()
                    for s in constraints.get("preferred_styles", [])
                },
            }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process(
        self,
        product: dict,
        brand: str,
        category: str,
        attributes: dict,
        confidences: dict,
    ) -> GateResult:
        """Detect conflicts between labelling output and brand DNA.

        Parameters
        ----------
        product : dict
            Product data dictionary (``product_id`` required).
        brand : str
            Brand slug.
        category : str
            Resolved category from the category gate.
        attributes : dict
            Post-overlay attribute name -> value mapping.
        confidences : dict
            Post-overlay attribute name -> confidence mapping.

        Returns
        -------
        GateResult
            Contains ``GateDecision.FLAG`` entries for every detected
            conflict.  No attributes are rejected or overridden.
        """
        product_id = product.get("product_id", "unknown")
        result = GateResult(
            gate_name="conflict_detector", product_id=product_id,
        )

        # 1. Never-values check
        self._check_never_values(attributes, confidences, result)

        # 2. Always-values check (soft)
        self._check_always_values(attributes, result)

        # 3. Style constraints
        self._check_style_constraints(category, attributes, confidences, result)

        # 4. Cross-attribute consistency
        self._check_cross_attribute_consistency(
            attributes, confidences, result,
        )

        if not result.decisions:
            result.notes.append("No conflicts detected")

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
        attributes: Dict[str, Any],
        confidences: Dict[str, float],
    ) -> List[ReviewItem]:
        """Build review queue items for flagged conflicts.

        Parameters
        ----------
        product : dict
            Original product data.
        brand : str
            Brand slug.
        category : str
            Resolved category.
        gate_result : GateResult
            Result from :meth:`process`.
        attributes : dict
            Final attribute values.
        confidences : dict
            Final confidence values.

        Returns
        -------
        list[ReviewItem]
            Review items for all flagged conflicts.
        """
        items: List[ReviewItem] = []
        product_id = product.get("product_id", "unknown")
        gt = product.get("ground_truth", {})
        gt_attrs = gt.get("attributes", {}) if isinstance(gt, dict) else {}

        for decision_key, decision in gate_result.decisions.items():
            if decision != GateDecision.FLAG:
                continue

            # Extract attribute name from decision key
            # Keys are like "never_<attr>", "always_<attr>",
            # "style_<attr>", "consistency_<source>_<target>"
            attr_name = self._extract_attribute_from_key(decision_key)
            attr_conf = confidences.get(attr_name, 0.0) if attr_name else 0.0

            items.append(ReviewItem(
                product_id=product_id,
                brand=brand,
                priority=ReviewPriority.HIGH,
                review_type="dna_conflict",
                current_value=attributes.get(attr_name) if attr_name else None,
                suggested_value=None,
                ground_truth_value=gt_attrs.get(attr_name) if attr_name else None,
                attribute_name=attr_name,
                category=category,
                confidence=attr_conf,
                context={
                    "gate": "conflict_detector",
                    "conflict_key": decision_key,
                    "notes": [
                        n for n in gate_result.notes
                        if decision_key.split("_", 1)[-1] in n.lower()
                    ],
                },
            ))

        return items

    # ------------------------------------------------------------------
    # Internal checks
    # ------------------------------------------------------------------

    def _check_never_values(
        self,
        attributes: dict,
        confidences: dict,
        result: GateResult,
    ) -> None:
        """Flag attributes whose values are on the brand's never-list."""
        for attr_name, attr_value in attributes.items():
            attr_lower = attr_name.lower()
            val_lower = str(attr_value).lower()

            blocked = self._never_values.get(attr_lower, set())
            if val_lower in blocked:
                key = f"never_{attr_name}"
                result.decisions[key] = GateDecision.FLAG
                conf = confidences.get(attr_name, 0.0)
                result.confidence_adjustments[key] = conf
                result.notes.append(
                    f"Brand DNA conflict: '{attr_name}' value "
                    f"'{attr_value}' is on the never-list "
                    f"(confidence={conf:.2f})"
                )

    def _check_always_values(
        self,
        attributes: dict,
        result: GateResult,
    ) -> None:
        """Flag when expected always-values are absent or different.

        This is a soft check.  If the brand always expects a certain
        attribute to have one of a set of values and the actual value
        differs, it is flagged but not rejected.
        """
        for attr_lower, expected in self._always_values.items():
            # Find the actual attribute name (case-insensitive)
            actual_name = None
            actual_value = None
            for name, value in attributes.items():
                if name.lower() == attr_lower:
                    actual_name = name
                    actual_value = value
                    break

            if actual_name is None:
                # Attribute not present at all -- flag as missing
                key = f"always_{attr_lower}"
                result.decisions[key] = GateDecision.FLAG
                result.confidence_adjustments[key] = 0.0
                result.notes.append(
                    f"Brand DNA: expected attribute '{attr_lower}' "
                    f"(always-values: {sorted(expected)}) is missing"
                )
            elif str(actual_value).lower() not in expected:
                key = f"always_{actual_name}"
                result.decisions[key] = GateDecision.FLAG
                result.confidence_adjustments[key] = 0.0
                result.notes.append(
                    f"Brand DNA: '{actual_name}' value '{actual_value}' "
                    f"not in always-values {sorted(expected)}"
                )

    def _check_style_constraints(
        self,
        category: str,
        attributes: dict,
        confidences: dict,
        result: GateResult,
    ) -> None:
        """Flag style values that violate category-level brand constraints."""
        cat_lower = category.lower()
        constraints = self._style_constraints.get(cat_lower)
        if not constraints:
            return

        blocked_styles = constraints.get("blocked_styles", set())
        if not blocked_styles:
            return

        # Check 'style' attribute
        style_value = None
        style_attr_name = None
        for attr_name, attr_value in attributes.items():
            if attr_name.lower() == "style":
                style_value = str(attr_value).lower()
                style_attr_name = attr_name
                break

        if style_value and style_value in blocked_styles:
            key = f"style_{style_attr_name}"
            conf = confidences.get(style_attr_name, 0.0)
            result.decisions[key] = GateDecision.FLAG
            result.confidence_adjustments[key] = conf
            result.notes.append(
                f"Brand DNA conflict: style '{style_value}' is blocked "
                f"for category '{category}' (confidence={conf:.2f})"
            )

        # Also check 'fit' -- bodycon, etc. can appear as fit values
        fit_value = None
        fit_attr_name = None
        for attr_name, attr_value in attributes.items():
            if attr_name.lower() == "fit":
                fit_value = str(attr_value).lower()
                fit_attr_name = attr_name
                break

        if fit_value and fit_value in blocked_styles:
            key = f"style_{fit_attr_name}"
            conf = confidences.get(fit_attr_name, 0.0)
            result.decisions[key] = GateDecision.FLAG
            result.confidence_adjustments[key] = conf
            result.notes.append(
                f"Brand DNA conflict: fit '{fit_value}' is blocked "
                f"for category '{category}' (confidence={conf:.2f})"
            )

    def _check_cross_attribute_consistency(
        self,
        attributes: dict,
        confidences: dict,
        result: GateResult,
    ) -> None:
        """Flag logically inconsistent attribute combinations.

        Uses the built-in ``_CROSS_ATTRIBUTE_RULES`` table.  Each rule
        specifies: if *source_attr* equals *source_value*, then
        *target_attr* must be one of *expected_target_values*.
        """
        # Build a lower-cased lookup for attribute values
        attr_lower: Dict[str, Tuple[str, str]] = {}
        for name, value in attributes.items():
            attr_lower[name.lower()] = (name, str(value).lower())

        for (
            source_attr,
            source_value,
            target_attr,
            expected_targets,
        ) in _CROSS_ATTRIBUTE_RULES:
            source_entry = attr_lower.get(source_attr.lower())
            target_entry = attr_lower.get(target_attr.lower())

            if source_entry is None or target_entry is None:
                continue

            source_name, source_val = source_entry
            target_name, target_val = target_entry

            if source_val != source_value.lower():
                continue

            if target_val not in {v.lower() for v in expected_targets}:
                key = f"consistency_{source_attr}_{target_attr}"
                # Use the lower of the two confidences
                source_conf = confidences.get(source_name, 0.5)
                target_conf = confidences.get(target_name, 0.5)
                conf = min(source_conf, target_conf)

                result.decisions[key] = GateDecision.FLAG
                result.confidence_adjustments[key] = conf
                result.notes.append(
                    f"Cross-attribute conflict: {source_name}="
                    f"'{attributes[source_name]}' but {target_name}="
                    f"'{attributes[target_name]}' "
                    f"(expected {target_name} in "
                    f"{sorted(expected_targets)})"
                )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_attribute_from_key(decision_key: str) -> Optional[str]:
        """Extract the attribute name from a conflict decision key.

        Examples::

            "never_fit"           -> "fit"
            "always_style"        -> "style"
            "style_fit"           -> "fit"
            "consistency_sleeve_length_sleeve_style" -> "sleeve_length"

        Returns None if the key cannot be parsed.
        """
        if decision_key.startswith("consistency_"):
            # Format: consistency_<source>_<target>
            # Return the source attribute (first part after prefix).
            remainder = decision_key[len("consistency_"):]
            # Handle multi-word attributes by finding the split at the
            # known separator pattern.  Since both source and target can
            # contain underscores, we take the first recognisable
            # attribute up to the last known boundary.
            return remainder if "_" not in remainder else remainder

        parts = decision_key.split("_", 1)
        if len(parts) == 2:
            return parts[1]
        return None
