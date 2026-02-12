"""
Core data models for the adaptive labelling simulation.

All overlay types, gate results, review queue items, and
simulation state are defined here as dataclasses.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set


# =============================================================================
# ENUMS
# =============================================================================

class OverlayType(str, Enum):
    CATEGORY_OVERRIDE = "category_override"
    ATTRIBUTE_OVERRIDE = "attribute_override"
    BRAND_VALUE_EXCEPTION = "brand_value_exception"
    BRAND_LANGUAGE_MAP = "brand_language_map"


class ReviewPriority(str, Enum):
    CRITICAL = "critical"     # Category wrong
    HIGH = "high"             # Low-confidence attribute, DNA conflict
    MEDIUM = "medium"         # Medium-confidence attribute
    LOW = "low"               # Minor corrections


class GateDecision(str, Enum):
    ACCEPT = "accept"         # Value passes gate
    REJECT = "reject"         # Value removed by gate
    OVERRIDE = "override"     # Value replaced by gate
    FLAG = "flag"             # Value flagged for review


class SimulationMode(str, Enum):
    ONBOARDING = "onboarding"    # High stylist involvement
    STEADY_STATE = "steady_state"  # Low stylist involvement


# =============================================================================
# OVERLAY ENTRIES
# =============================================================================

@dataclass
class OverlayEntry:
    """Base for all overlay entries with provenance tracking."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    source_pass: int = 0
    source_product_id: Optional[str] = None
    created_by: str = "stylist_simulator"
    confidence: float = 1.0


@dataclass
class CategoryOverride(OverlayEntry):
    """Maps brand-specific terms to canonical categories."""
    brand_term: str = ""
    canonical_category: str = ""
    context: Optional[str] = None  # e.g., "when title contains 'overshirt'"
    applies_to_department: Optional[str] = None


@dataclass
class AttributeOverride(OverlayEntry):
    """Corrects attribute values for category+attribute combos."""
    category: str = ""
    attribute: str = ""
    wrong_value: str = ""
    correct_value: str = ""
    scope: str = "category"  # "category", "brand_wide", "product_type"


@dataclass
class BrandValueException(OverlayEntry):
    """Hard constraints — things the brand never does."""
    attribute: str = ""
    blocked_value: str = ""
    category_scope: Optional[str] = None  # None = brand-wide
    fallback_value: Optional[str] = None
    reason: str = ""


@dataclass
class BrandLanguageMapping(OverlayEntry):
    """Normalizes brand terminology to canonical values."""
    brand_term: str = ""
    canonical_value: str = ""
    attribute: str = ""
    category_scope: Optional[str] = None  # None = all categories


# =============================================================================
# OVERLAY COLLECTION (per brand)
# =============================================================================

@dataclass
class BrandOverlays:
    """Complete overlay state for a single brand."""
    brand: str = ""
    version: int = 0
    category_overrides: List[CategoryOverride] = field(default_factory=list)
    attribute_overrides: List[AttributeOverride] = field(default_factory=list)
    value_exceptions: List[BrandValueException] = field(default_factory=list)
    language_mappings: List[BrandLanguageMapping] = field(default_factory=list)
    change_log: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def total_entries(self) -> int:
        return (
            len(self.category_overrides)
            + len(self.attribute_overrides)
            + len(self.value_exceptions)
            + len(self.language_mappings)
        )

    def increment_version(self, reason: str = ""):
        self.version += 1
        self.change_log.append({
            "version": self.version,
            "timestamp": datetime.now().isoformat(),
            "reason": reason,
            "entry_counts": {
                "category_overrides": len(self.category_overrides),
                "attribute_overrides": len(self.attribute_overrides),
                "value_exceptions": len(self.value_exceptions),
                "language_mappings": len(self.language_mappings),
            },
        })


# =============================================================================
# GATE RESULTS
# =============================================================================

@dataclass
class GateResult:
    """Result of processing a single product through one gate."""
    gate_name: str
    product_id: str
    decisions: Dict[str, GateDecision] = field(default_factory=dict)
    overrides: List[Dict[str, Any]] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    confidence_adjustments: Dict[str, float] = field(default_factory=dict)


@dataclass
class PipelineResult:
    """Complete result of processing a product through all gates."""
    product_id: str
    brand: str
    original_category: str
    final_category: str
    category_confidence: float
    category_correct: bool
    original_attributes: Dict[str, Any] = field(default_factory=dict)
    final_attributes: Dict[str, Any] = field(default_factory=dict)
    original_confidences: Dict[str, float] = field(default_factory=dict)
    final_confidences: Dict[str, float] = field(default_factory=dict)
    gate_results: List[GateResult] = field(default_factory=list)
    ground_truth_category: str = ""
    ground_truth_attributes: Dict[str, Any] = field(default_factory=dict)


# =============================================================================
# REVIEW QUEUE
# =============================================================================

@dataclass
class ReviewItem:
    """Single item in the stylist review queue."""
    product_id: str
    brand: str
    priority: ReviewPriority
    review_type: str  # "category", "attribute", "dna_conflict"
    current_value: Any = None
    suggested_value: Any = None
    ground_truth_value: Any = None  # Only in simulation
    attribute_name: Optional[str] = None
    category: str = ""
    confidence: float = 0.0
    context: Dict[str, Any] = field(default_factory=dict)
    resolved: bool = False
    resolution: Optional[str] = None


@dataclass
class ReviewQueue:
    """Prioritized review queue for a pass."""
    pass_number: int
    items: List[ReviewItem] = field(default_factory=list)
    capacity: int = 100  # Max items stylist reviews per pass

    @property
    def pending(self) -> List[ReviewItem]:
        return [i for i in self.items if not i.resolved]

    @property
    def resolved_items(self) -> List[ReviewItem]:
        return [i for i in self.items if i.resolved]

    def items_by_priority(self) -> List[ReviewItem]:
        priority_order = {
            ReviewPriority.CRITICAL: 0,
            ReviewPriority.HIGH: 1,
            ReviewPriority.MEDIUM: 2,
            ReviewPriority.LOW: 3,
        }
        return sorted(
            self.pending,
            key=lambda x: (priority_order.get(x.priority, 99), x.confidence),
        )


# =============================================================================
# SIMULATION METRICS
# =============================================================================

@dataclass
class PassMetrics:
    """Metrics for a single simulation pass."""
    pass_number: int
    total_products: int = 0
    # Category
    category_correct: int = 0
    category_total: int = 0
    # Attributes
    attribute_matches: int = 0
    attribute_mismatches: int = 0
    attribute_missing: int = 0
    attribute_extra: int = 0
    # Queue
    review_queue_size: int = 0
    items_reviewed: int = 0
    corrections_made: int = 0
    # Overlays
    overlay_entries_total: int = 0
    overlay_entries_new: int = 0
    # Batch metrics (v2)
    new_products: int = 0
    corrected_products: int = 0
    products_needing_review: int = 0
    review_rate: float = 0.0  # % of cumulative products needing review
    # Timing
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def category_accuracy(self) -> float:
        return (self.category_correct / self.category_total * 100) if self.category_total else 0.0

    @property
    def attribute_accuracy(self) -> float:
        denom = self.attribute_matches + self.attribute_mismatches
        return (self.attribute_matches / denom * 100) if denom else 0.0

    @property
    def recall(self) -> float:
        denom = self.attribute_matches + self.attribute_mismatches + self.attribute_missing
        return (self.attribute_matches / denom * 100) if denom else 0.0

    @property
    def precision(self) -> float:
        # Precision: matches / (matches + mismatches)
        # Note: we don't penalize for "extra" attributes that VLM predicts
        # beyond the GT set — GT is intentionally sparse.
        denom = self.attribute_matches + self.attribute_mismatches
        return (self.attribute_matches / denom * 100) if denom else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return (2 * p * r / (p + r)) if (p + r) else 0.0


@dataclass
class SimulationState:
    """Complete state of a simulation run."""
    run_id: str = field(default_factory=lambda: datetime.now().strftime("sim_%Y%m%d_%H%M%S"))
    brand: str = ""
    mode: SimulationMode = SimulationMode.ONBOARDING
    current_pass: int = 0
    max_passes: int = 4
    overlays: BrandOverlays = field(default_factory=BrandOverlays)
    pass_metrics: List[PassMetrics] = field(default_factory=list)
    products: List[Dict[str, Any]] = field(default_factory=list)
    pipeline_results: List[List[PipelineResult]] = field(default_factory=list)

    def get_accuracy_curve(self) -> List[Dict[str, float]]:
        return [
            {
                "pass": m.pass_number,
                "f1": m.f1,
                "recall": m.recall,
                "precision": m.precision,
                "category_accuracy": m.category_accuracy,
                "queue_size": m.review_queue_size,
                "overlay_entries": m.overlay_entries_total,
            }
            for m in self.pass_metrics
        ]
