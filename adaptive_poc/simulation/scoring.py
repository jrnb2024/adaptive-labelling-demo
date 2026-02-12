"""
Scoring Engine — computes accuracy metrics per pass.

Calculates:
- Category accuracy
- Attribute accuracy, recall, precision, F1
- Per-attribute breakdown
- Per-brand breakdown
- Overlay coverage and effectiveness
- Queue size reduction tracking
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Optional

from adaptive_poc.models import (
    BrandOverlays,
    PassMetrics,
    PipelineResult,
    ReviewQueue,
)


class ScoringEngine:
    """Computes comprehensive accuracy metrics."""

    def score_pass(
        self,
        pass_number: int,
        pipeline_results: List[PipelineResult],
        review_queue: ReviewQueue,
        overlays: BrandOverlays,
        corrections_made: int = 0,
        new_overlay_entries: int = 0,
    ) -> PassMetrics:
        """
        Score a complete pass and return PassMetrics.
        """
        metrics = PassMetrics(pass_number=pass_number)
        metrics.total_products = len(pipeline_results)

        # Category scoring
        for result in pipeline_results:
            metrics.category_total += 1
            if result.category_correct:
                metrics.category_correct += 1

        # Attribute scoring
        for result in pipeline_results:
            gt_attrs = result.ground_truth_attributes
            pred_attrs = result.final_attributes

            for attr, gt_value in gt_attrs.items():
                pred_value = pred_attrs.get(attr)
                if pred_value is None:
                    metrics.attribute_missing += 1
                elif self._values_match(pred_value, gt_value):
                    metrics.attribute_matches += 1
                else:
                    metrics.attribute_mismatches += 1

            # Extra attributes (in prediction but not in GT)
            for attr in pred_attrs:
                if attr not in gt_attrs:
                    metrics.attribute_extra += 1

        # Queue and overlay stats
        metrics.review_queue_size = len(review_queue.items)
        metrics.items_reviewed = len(review_queue.resolved_items)
        metrics.corrections_made = corrections_made
        metrics.overlay_entries_total = overlays.total_entries
        metrics.overlay_entries_new = new_overlay_entries

        return metrics

    def score_per_attribute(
        self, pipeline_results: List[PipelineResult]
    ) -> Dict[str, Dict[str, Any]]:
        """
        Compute per-attribute accuracy breakdown.

        Returns dict of attr_name → {matches, mismatches, missing, accuracy, total}.
        """
        attr_stats: Dict[str, Dict[str, int]] = defaultdict(
            lambda: {"matches": 0, "mismatches": 0, "missing": 0, "extra": 0}
        )

        for result in pipeline_results:
            gt_attrs = result.ground_truth_attributes
            pred_attrs = result.final_attributes

            for attr, gt_value in gt_attrs.items():
                pred_value = pred_attrs.get(attr)
                if pred_value is None:
                    attr_stats[attr]["missing"] += 1
                elif self._values_match(pred_value, gt_value):
                    attr_stats[attr]["matches"] += 1
                else:
                    attr_stats[attr]["mismatches"] += 1

            for attr in pred_attrs:
                if attr not in gt_attrs:
                    attr_stats[attr]["extra"] += 1

        # Compute accuracy per attribute
        result = {}
        for attr, stats in sorted(attr_stats.items()):
            total = stats["matches"] + stats["mismatches"]
            accuracy = (stats["matches"] / total * 100) if total else 0.0
            recall_denom = stats["matches"] + stats["mismatches"] + stats["missing"]
            recall = (stats["matches"] / recall_denom * 100) if recall_denom else 0.0
            result[attr] = {
                "matches": stats["matches"],
                "mismatches": stats["mismatches"],
                "missing": stats["missing"],
                "extra": stats["extra"],
                "total": total,
                "accuracy": round(accuracy, 1),
                "recall": round(recall, 1),
            }

        return result

    def score_per_brand(
        self, pipeline_results: List[PipelineResult]
    ) -> Dict[str, Dict[str, Any]]:
        """
        Compute per-brand accuracy breakdown.
        """
        brand_stats: Dict[str, Dict[str, int]] = defaultdict(
            lambda: {
                "matches": 0, "mismatches": 0, "missing": 0,
                "cat_correct": 0, "cat_total": 0, "products": 0,
            }
        )

        for result in pipeline_results:
            b = result.brand
            brand_stats[b]["products"] += 1
            brand_stats[b]["cat_total"] += 1
            if result.category_correct:
                brand_stats[b]["cat_correct"] += 1

            gt_attrs = result.ground_truth_attributes
            pred_attrs = result.final_attributes

            for attr, gt_value in gt_attrs.items():
                pred_value = pred_attrs.get(attr)
                if pred_value is None:
                    brand_stats[b]["missing"] += 1
                elif self._values_match(pred_value, gt_value):
                    brand_stats[b]["matches"] += 1
                else:
                    brand_stats[b]["mismatches"] += 1

        result = {}
        for brand, stats in sorted(brand_stats.items()):
            denom = stats["matches"] + stats["mismatches"]
            accuracy = (stats["matches"] / denom * 100) if denom else 0.0
            recall_denom = stats["matches"] + stats["mismatches"] + stats["missing"]
            recall = (stats["matches"] / recall_denom * 100) if recall_denom else 0.0
            cat_acc = (
                stats["cat_correct"] / stats["cat_total"] * 100
                if stats["cat_total"] else 0.0
            )
            result[brand] = {
                "products": stats["products"],
                "accuracy": round(accuracy, 1),
                "recall": round(recall, 1),
                "category_accuracy": round(cat_acc, 1),
                "matches": stats["matches"],
                "mismatches": stats["mismatches"],
                "missing": stats["missing"],
            }

        return result

    def compare_passes(
        self, metrics_list: List[PassMetrics]
    ) -> List[Dict[str, Any]]:
        """
        Compare metrics across passes to show improvement curve.
        """
        comparisons = []
        for i, metrics in enumerate(metrics_list):
            entry = {
                "pass": metrics.pass_number,
                "f1": round(metrics.f1, 1),
                "recall": round(metrics.recall, 1),
                "precision": round(metrics.precision, 1),
                "category_accuracy": round(metrics.category_accuracy, 1),
                "queue_size": metrics.review_queue_size,
                "overlay_entries": metrics.overlay_entries_total,
            }
            # v2 batch metrics
            entry["review_rate"] = round(getattr(metrics, 'review_rate', 0), 1)
            entry["corrected_products"] = getattr(metrics, 'corrected_products', 0)

            if i > 0:
                prev = metrics_list[i - 1]
                entry["f1_delta"] = round(metrics.f1 - prev.f1, 1)
                entry["recall_delta"] = round(metrics.recall - prev.recall, 1)
                entry["queue_reduction"] = prev.review_queue_size - metrics.review_queue_size
            comparisons.append(entry)
        return comparisons

    @staticmethod
    def _values_match(pred: Any, gt: Any) -> bool:
        """Case-insensitive value comparison."""
        return str(pred).strip().lower() == str(gt).strip().lower()
