"""
Review Queue Generator — builds prioritized stylist review queues from gate results.

Takes the output of all gates (category, attribute, conflict) and produces
a prioritized queue of items requiring human review, ordered by:
1. Category errors (CRITICAL)
2. Brand DNA conflicts (HIGH)
3. Low-confidence attributes (HIGH/MEDIUM)
4. Minor corrections (LOW)
"""

from __future__ import annotations

from typing import Any, Dict, List

from adaptive_poc.models import (
    GateDecision,
    GateResult,
    PipelineResult,
    ReviewItem,
    ReviewPriority,
    ReviewQueue,
)


class ReviewQueueGenerator:
    """Generates prioritized review queues from pipeline results."""

    def __init__(
        self,
        confidence_threshold_low: float = 0.5,
        confidence_threshold_medium: float = 0.7,
        max_queue_size: int = 200,
    ):
        self.confidence_threshold_low = confidence_threshold_low
        self.confidence_threshold_medium = confidence_threshold_medium
        self.max_queue_size = max_queue_size

    def generate(
        self,
        pipeline_results: List[PipelineResult],
        pass_number: int,
    ) -> ReviewQueue:
        """
        Generate a review queue from pipeline results.

        Scans all products for:
        - Wrong categories (vs ground truth in simulation)
        - Flagged attributes from gates
        - Low-confidence values
        - DNA conflicts
        """
        queue = ReviewQueue(pass_number=pass_number)

        for result in pipeline_results:
            items = self._generate_items_for_product(result)
            queue.items.extend(items)

        # Sort by priority then confidence (lowest first)
        queue.items = queue.items_by_priority()

        # Cap at max size
        if len(queue.items) > self.max_queue_size:
            queue.items = queue.items[: self.max_queue_size]

        return queue

    def _generate_items_for_product(
        self, result: PipelineResult
    ) -> List[ReviewItem]:
        """Generate review items for a single product."""
        items = []

        # 1. Category review items
        if not result.category_correct:
            items.append(
                ReviewItem(
                    product_id=result.product_id,
                    brand=result.brand,
                    priority=ReviewPriority.CRITICAL,
                    review_type="category",
                    current_value=result.final_category,
                    ground_truth_value=result.ground_truth_category,
                    category=result.final_category,
                    confidence=result.category_confidence,
                    context={
                        "original_category": result.original_category,
                        "final_category": result.final_category,
                        "ground_truth": result.ground_truth_category,
                    },
                )
            )

        # 2. Process gate results for attribute-level items
        gt_attrs = result.ground_truth_attributes

        for gate_result in result.gate_results:
            for attr, decision in gate_result.decisions.items():
                if decision == GateDecision.FLAG:
                    # Flagged items need review
                    vlm_value = result.final_attributes.get(attr)
                    gt_value = gt_attrs.get(attr)
                    conf = result.final_confidences.get(attr, 0.0)

                    if gate_result.gate_name == "conflict_detector":
                        priority = ReviewPriority.HIGH
                        review_type = "dna_conflict"
                    elif conf < self.confidence_threshold_low:
                        priority = ReviewPriority.HIGH
                        review_type = "attribute"
                    else:
                        priority = ReviewPriority.MEDIUM
                        review_type = "attribute"

                    items.append(
                        ReviewItem(
                            product_id=result.product_id,
                            brand=result.brand,
                            priority=priority,
                            review_type=review_type,
                            attribute_name=attr,
                            current_value=vlm_value,
                            ground_truth_value=gt_value,
                            category=result.final_category,
                            confidence=conf,
                            context={
                                "gate": gate_result.gate_name,
                                "decision": decision.value,
                                "notes": gate_result.notes,
                            },
                        )
                    )

        # 3. Check for attribute mismatches not already flagged
        flagged_attrs = set()
        for gate_result in result.gate_results:
            flagged_attrs.update(
                attr
                for attr, d in gate_result.decisions.items()
                if d == GateDecision.FLAG
            )

        for attr, gt_value in gt_attrs.items():
            if attr in flagged_attrs:
                continue
            vlm_value = result.final_attributes.get(attr)
            if vlm_value is not None and str(vlm_value).lower() != str(gt_value).lower():
                conf = result.final_confidences.get(attr, 0.5)
                if conf < self.confidence_threshold_medium:
                    items.append(
                        ReviewItem(
                            product_id=result.product_id,
                            brand=result.brand,
                            priority=ReviewPriority.MEDIUM,
                            review_type="attribute",
                            attribute_name=attr,
                            current_value=vlm_value,
                            ground_truth_value=gt_value,
                            category=result.final_category,
                            confidence=conf,
                        )
                    )

        # 4. Missing attributes (in GT but not in VLM)
        for attr, gt_value in gt_attrs.items():
            if attr not in result.final_attributes:
                items.append(
                    ReviewItem(
                        product_id=result.product_id,
                        brand=result.brand,
                        priority=ReviewPriority.LOW,
                        review_type="missing_attribute",
                        attribute_name=attr,
                        current_value=None,
                        ground_truth_value=gt_value,
                        category=result.final_category,
                        confidence=0.0,
                    )
                )

        return items
