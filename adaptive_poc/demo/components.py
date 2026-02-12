"""
Reusable UI components for the adaptive labelling demo.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import streamlit as st
import plotly.graph_objects as go

from adaptive_poc.models import PassMetrics, PipelineResult


# =============================================================================
# CSS
# =============================================================================

DEMO_CSS = """
<style>
    .stage-header {
        background: linear-gradient(135deg, #1e1e2e 0%, #2d2d44 100%);
        color: white;
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
    }
    .stage-header h2 { margin: 0; color: white; }
    .stage-header p { color: #a0a0b0; margin: 0.5rem 0 0; }

    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .metric-card-green {
        background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%);
        padding: 20px; border-radius: 10px; color: white; text-align: center;
    }
    .metric-card-amber {
        background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
        padding: 20px; border-radius: 10px; color: white; text-align: center;
    }
    .metric-card-red {
        background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
        padding: 20px; border-radius: 10px; color: white; text-align: center;
    }
    .big-number { font-size: 36px; font-weight: bold; }
    .metric-label { font-size: 14px; opacity: 0.9; }

    .confidence-high { color: #22c55e; font-weight: bold; }
    .confidence-medium { color: #f59e0b; font-weight: bold; }
    .confidence-low { color: #ef4444; font-weight: bold; }

    .attr-matched { background-color: #dcfce7; color: #166534; padding: 2px 8px; border-radius: 4px; }
    .attr-mismatched { background-color: #fee2e2; color: #991b1b; padding: 2px 8px; border-radius: 4px; }
    .attr-missing { background-color: #fef3c7; color: #92400e; padding: 2px 8px; border-radius: 4px; }
    .attr-extra { background-color: #e0e7ff; color: #3730a3; padding: 2px 8px; border-radius: 4px; }

    .overlay-card {
        background: #f8f9fa; border-left: 4px solid #667eea;
        padding: 12px 16px; margin: 8px 0; border-radius: 0 8px 8px 0;
    }

    .progress-step { display: inline-block; padding: 4px 12px; margin: 2px;
        border-radius: 16px; font-size: 13px; }
    .step-done { background: #dcfce7; color: #166534; }
    .step-current { background: #667eea; color: white; font-weight: bold; }
    .step-future { background: #f1f5f9; color: #94a3b8; }
</style>
"""


def inject_css():
    """Inject custom CSS once."""
    st.markdown(DEMO_CSS, unsafe_allow_html=True)


# =============================================================================
# STAGE HEADER
# =============================================================================

def render_stage_header(title: str, subtitle: str = "", stage_num: int = 0, total_stages: int = 6):
    """Render a dark gradient header for a stage."""
    st.markdown(f"""
    <div class="stage-header">
        <h2>Stage {stage_num}: {title}</h2>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


# =============================================================================
# METRICS
# =============================================================================

def render_metric_card(label: str, value: str, card_class: str = "metric-card"):
    """Render a gradient metric card."""
    st.markdown(f"""
    <div class="{card_class}">
        <div class="big-number">{value}</div>
        <div class="metric-label">{label}</div>
    </div>
    """, unsafe_allow_html=True)


def render_metrics_row(metrics: PassMetrics):
    """Render a row of key metrics."""
    cols = st.columns(5)
    with cols[0]:
        render_metric_card("F1 Score", f"{metrics.f1:.1f}%")
    with cols[1]:
        cls = "metric-card-green" if metrics.category_accuracy >= 90 else "metric-card-amber"
        render_metric_card("Category Accuracy", f"{metrics.category_accuracy:.1f}%", cls)
    with cols[2]:
        render_metric_card("Recall", f"{metrics.recall:.1f}%")
    with cols[3]:
        render_metric_card("Precision", f"{metrics.precision:.1f}%")
    with cols[4]:
        rate = getattr(metrics, 'review_rate', 100)
        cls = "metric-card-green" if rate < 30 else ("metric-card-amber" if rate < 60 else "metric-card-red")
        render_metric_card("Review Rate", f"{rate:.0f}%", cls)


# =============================================================================
# CONFIDENCE
# =============================================================================

def confidence_icon(value: float) -> str:
    if value >= 0.8:
        return "🟢"
    elif value >= 0.5:
        return "🟡"
    return "🔴"


def confidence_color(value: float) -> str:
    if value >= 0.8:
        return "#22c55e"
    elif value >= 0.5:
        return "#f59e0b"
    return "#ef4444"


def render_confidence_bar(value: float, width: int = 100):
    """Render a horizontal confidence bar."""
    pct = int(value * 100)
    color = confidence_color(value)
    st.markdown(
        f'<div style="background:#e5e7eb; border-radius:4px; height:8px; width:{width}px; display:inline-block;">'
        f'<div style="background:{color}; border-radius:4px; height:8px; width:{pct}%;"></div>'
        f'</div> <span style="color:{color}; font-size:12px; font-weight:bold;">{pct}%</span>',
        unsafe_allow_html=True,
    )


# =============================================================================
# PRODUCT CARDS
# =============================================================================

def render_product_card_view(product: Dict, result: PipelineResult):
    """Read-only product card showing VLM results vs ground truth."""
    title = product.get("title", "Untitled")
    image_url = product.get("image_url", "")
    icon = confidence_icon(result.category_confidence)

    with st.expander(
        f"{icon} **{title}** | {result.final_category} "
        f"({result.category_confidence:.0%})",
        expanded=False,
    ):
        col_img, col_info = st.columns([1, 2])

        with col_img:
            if image_url:
                st.image(image_url, width=200)
            st.caption(f"ID: {result.product_id}")

        with col_info:
            # Category row
            if result.category_correct:
                st.markdown(f"**Category:** {result.final_category} ✅")
            else:
                st.markdown(
                    f"**Category:** ~~{result.final_category}~~ → "
                    f"**{result.ground_truth_category}** ❌"
                )

            # Attributes
            st.markdown("**Attributes:**")
            gt_attrs = result.ground_truth_attributes

            for attr, value in sorted(result.final_attributes.items()):
                conf = result.final_confidences.get(attr, 0.5)
                gt_val = gt_attrs.get(attr)
                icon = confidence_icon(conf)

                if gt_val is None:
                    # Extra attribute
                    st.markdown(f"{icon} `{attr}`: {value} ({conf:.0%}) "
                                f"<span class='attr-extra'>extra</span>",
                                unsafe_allow_html=True)
                elif str(value).lower() == str(gt_val).lower():
                    st.markdown(f"{icon} `{attr}`: {value} ({conf:.0%}) "
                                f"<span class='attr-matched'>✓</span>",
                                unsafe_allow_html=True)
                else:
                    st.markdown(f"{icon} `{attr}`: ~~{value}~~ → **{gt_val}** ({conf:.0%}) "
                                f"<span class='attr-mismatched'>✗</span>",
                                unsafe_allow_html=True)

            # Missing attributes
            for attr, gt_val in sorted(gt_attrs.items()):
                if attr not in result.final_attributes:
                    st.markdown(f"🔴 `{attr}`: *missing* (GT: {gt_val}) "
                                f"<span class='attr-missing'>missing</span>",
                                unsafe_allow_html=True)


# =============================================================================
# CHARTS
# =============================================================================

def render_improvement_chart(metrics_list: List[PassMetrics]):
    """Render F1/recall/precision improvement curve."""
    if not metrics_list:
        return

    passes = [m.pass_number for m in metrics_list]
    f1s = [m.f1 for m in metrics_list]
    recalls = [m.recall for m in metrics_list]
    precisions = [m.precision for m in metrics_list]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=passes, y=f1s, name="F1", mode="lines+markers",
                             line=dict(color="#667eea", width=3)))
    fig.add_trace(go.Scatter(x=passes, y=recalls, name="Recall", mode="lines+markers",
                             line=dict(color="#22c55e", width=2, dash="dash")))
    fig.add_trace(go.Scatter(x=passes, y=precisions, name="Precision", mode="lines+markers",
                             line=dict(color="#f59e0b", width=2, dash="dash")))

    fig.update_layout(
        title="Accuracy Improvement Curve",
        xaxis_title="Pass",
        yaxis_title="Score (%)",
        yaxis_range=[0, 105],
        template="plotly_white",
        height=350,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig, use_container_width=True)


def render_review_rate_chart(metrics_list: List[PassMetrics]):
    """Render review rate reduction chart."""
    if not metrics_list:
        return

    passes = [m.pass_number for m in metrics_list]
    rates = [getattr(m, 'review_rate', 100) for m in metrics_list]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=passes, y=rates,
        marker_color=["#ef4444" if r > 60 else "#f59e0b" if r > 30 else "#22c55e" for r in rates],
        text=[f"{r:.0f}%" for r in rates],
        textposition="auto",
    ))
    fig.update_layout(
        title="Review Rate by Pass",
        xaxis_title="Pass",
        yaxis_title="% Products Needing Review",
        yaxis_range=[0, 110],
        template="plotly_white",
        height=300,
    )
    st.plotly_chart(fig, use_container_width=True)


def render_category_distribution(products: List[Dict]):
    """Render category distribution bar chart."""
    from collections import Counter
    cats = Counter(p.get("ground_truth", {}).get("category", "Unknown") for p in products)
    sorted_cats = sorted(cats.items(), key=lambda x: -x[1])[:20]

    fig = go.Figure(go.Bar(
        x=[c[0] for c in sorted_cats],
        y=[c[1] for c in sorted_cats],
        marker_color="#667eea",
    ))
    fig.update_layout(
        title="Category Distribution (Top 20)",
        xaxis_title="Category",
        yaxis_title="Count",
        template="plotly_white",
        height=350,
        xaxis_tickangle=-45,
    )
    st.plotly_chart(fig, use_container_width=True)


# =============================================================================
# SIDEBAR / PROGRESS
# =============================================================================

STAGE_NAMES = [
    "Brand Onboarding",
    "VLM Baseline",
    "Category Review",
    "Attribute Review",
    "Incremental Batches",
    "Summary & Insights",
]


def render_sidebar_progress(current_stage: int):
    """Render workflow progress in sidebar."""
    st.sidebar.markdown("### Workflow Progress")
    for i, name in enumerate(STAGE_NAMES, 1):
        if i < current_stage:
            st.sidebar.markdown(f'<span class="progress-step step-done">✓ {i}. {name}</span>',
                                unsafe_allow_html=True)
        elif i == current_stage:
            st.sidebar.markdown(f'<span class="progress-step step-current">▸ {i}. {name}</span>',
                                unsafe_allow_html=True)
        else:
            st.sidebar.markdown(f'<span class="progress-step step-future">○ {i}. {name}</span>',
                                unsafe_allow_html=True)

    st.sidebar.markdown("---")


def render_overlay_panel(overlay_summary: Dict):
    """Render overlay inspector panel."""
    st.markdown("### Active Overlays")

    total = overlay_summary.get("total_entries", 0)
    if total == 0:
        st.info("No overlays generated yet. Overlays are created from patterns seen 3+ times.")
        return

    st.metric("Total Overlay Rules", total, delta=None)

    # Category overrides
    cat_overrides = overlay_summary.get("category_overrides", [])
    if cat_overrides:
        with st.expander(f"Category Overrides ({len(cat_overrides)})", expanded=True):
            for o in cat_overrides:
                st.markdown(
                    f'<div class="overlay-card">'
                    f'<strong>{o["brand_term"]}</strong> → {o["canonical"]} '
                    f'<span style="color:#94a3b8; font-size:12px;">(pass {o["pass"]})</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )

    # Attribute overrides
    attr_overrides = overlay_summary.get("attribute_overrides", [])
    if attr_overrides:
        with st.expander(f"Attribute Overrides ({len(attr_overrides)})"):
            for o in attr_overrides:
                st.markdown(
                    f'<div class="overlay-card">'
                    f'<strong>{o["category"]}.{o["attribute"]}</strong>: '
                    f'"{o["wrong"]}" → "{o["correct"]}" '
                    f'<span style="color:#94a3b8; font-size:12px;">(pass {o["pass"]})</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )

    # Language mappings
    lang_maps = overlay_summary.get("language_mappings", [])
    if lang_maps:
        with st.expander(f"Language Mappings ({len(lang_maps)})"):
            for o in lang_maps:
                st.markdown(
                    f'<div class="overlay-card">'
                    f'<strong>{o["attribute"]}</strong>: '
                    f'"{o["brand_term"]}" → "{o["canonical"]}" '
                    f'<span style="color:#94a3b8; font-size:12px;">(pass {o["pass"]})</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )
