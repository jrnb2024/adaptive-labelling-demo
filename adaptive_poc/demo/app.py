"""
Adaptive Labelling Interactive Demo — Main Streamlit App

Walk through the adaptive labelling workflow step by step:
  1. Brand Onboarding  — pick a brand, explore the catalogue
  2. VLM Baseline      — see raw AI predictions
  3. Category Review    — stylist corrects misclassifications
  4. Attribute Review   — review and correct attribute values
  5. Incremental Batches— new products with declining review rate
  6. Summary & Insights — improvement curves and narrative

Run with:
    streamlit run adaptive_poc/demo/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# ---------------------------------------------------------------------------
# Ensure project root is on sys.path so imports work
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from adaptive_poc.data_loader import DataLoader
from adaptive_poc.demo.components import inject_css, render_sidebar_progress
from adaptive_poc.demo.demo_engine import DemoEngine
from adaptive_poc.demo.pages import (
    render_stage_1,
    render_stage_2,
    render_stage_3,
    render_stage_4,
    render_stage_5,
    render_stage_6,
)


# =============================================================================
# PAGE CONFIG
# =============================================================================

st.set_page_config(
    page_title="Adaptive Labelling Demo",
    page_icon="🏷️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =============================================================================
# DATA LOADING (cached)
# =============================================================================

@st.cache_data(show_spinner="Loading product data...")
def load_all_products():
    """Load and merge all product data (test set + VLM results)."""
    loader = DataLoader(project_root=_PROJECT_ROOT)
    test_set = loader.load_test_set()
    vlm_results = loader.load_vlm_results()
    products = loader.merge_products(test_set, vlm_results)
    return products


@st.cache_data(show_spinner="Loading ontology...")
def load_ontology():
    """Load the canonical ontology."""
    loader = DataLoader(project_root=_PROJECT_ROOT)
    return loader.load_ontology()


@st.cache_data(show_spinner="Loading brand DNA...")
def load_brand_dna(brand: str):
    """Load brand DNA for a specific brand."""
    loader = DataLoader(project_root=_PROJECT_ROOT)
    return loader.load_brand_dna(brand)


# =============================================================================
# SESSION STATE INIT
# =============================================================================

def init_session_state():
    """Initialise all session state keys with defaults."""
    defaults = {
        "stage": 1,
        "brand": None,
        "products": [],
        "engine": None,
        "brand_dna": None,
        "all_products": None,
        "ontology": None,
    }
    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default


# =============================================================================
# SIDEBAR
# =============================================================================

def render_sidebar():
    """Render sidebar with progress, brand info, and controls."""
    current_stage = st.session_state.get("stage", 1)

    inject_css()
    render_sidebar_progress(current_stage)

    # Brand info
    brand = st.session_state.get("brand")
    if brand:
        st.sidebar.markdown(f"**Brand:** {brand.replace('_', ' ').title()}")
        products = st.session_state.get("products", [])
        st.sidebar.markdown(f"**Products:** {len(products)}")

        engine = st.session_state.get("engine")
        if engine:
            st.sidebar.markdown(f"**Corrected:** {engine.corrected_count}")
            st.sidebar.markdown(f"**Batches:** {len(engine.batches)}")
            if engine.pass_metrics:
                latest = engine.pass_metrics[-1]
                st.sidebar.markdown(f"**Latest F1:** {latest.f1:.1f}%")
                review_rate = getattr(latest, 'review_rate', 100)
                st.sidebar.markdown(f"**Review Rate:** {review_rate:.0f}%")

    st.sidebar.markdown("---")

    # Stage navigation (only allow going back to completed stages)
    st.sidebar.markdown("### Jump to Stage")
    for i in range(1, 7):
        if i < current_stage:
            if st.sidebar.button(f"← Stage {i}", key=f"nav_{i}", use_container_width=True):
                st.session_state["stage"] = i
                st.rerun()

    # Reset button
    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 Reset Demo", use_container_width=True):
        for key in list(st.session_state.keys()):
            if key not in ("all_products", "ontology"):
                del st.session_state[key]
        st.session_state["stage"] = 1
        st.rerun()


# =============================================================================
# ENGINE INITIALISATION
# =============================================================================

def ensure_engine():
    """Create the DemoEngine when brand is selected (if not already created)."""
    brand = st.session_state.get("brand")
    if not brand:
        return

    if st.session_state.get("engine") is not None:
        return

    products = st.session_state.get("products", [])
    ontology = st.session_state.get("ontology", {})

    if not products or not ontology:
        return

    # Load brand DNA
    brand_dna = load_brand_dna(brand)
    st.session_state["brand_dna"] = brand_dna

    # Create engine
    engine = DemoEngine(
        products=products,
        ontology=ontology,
        brand=brand,
        brand_dna=brand_dna,
    )
    st.session_state["engine"] = engine


# =============================================================================
# STAGE ROUTING
# =============================================================================

STAGE_RENDERERS = {
    1: render_stage_1,
    2: render_stage_2,
    3: render_stage_3,
    4: render_stage_4,
    5: render_stage_5,
    6: render_stage_6,
}


# =============================================================================
# MAIN
# =============================================================================

def main():
    """Main entry point."""
    # Init session state
    init_session_state()

    # Load global data
    if st.session_state["all_products"] is None:
        st.session_state["all_products"] = load_all_products()
    if st.session_state["ontology"] is None:
        st.session_state["ontology"] = load_ontology()

    # Ensure engine is created when brand is set
    ensure_engine()

    # Render sidebar
    render_sidebar()

    # Title
    st.markdown(
        "<h1 style='text-align:center; margin-bottom:0;'>🏷️ Adaptive Labelling Demo</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='text-align:center; color:#94a3b8; margin-top:0;'>"
        "Walk through the adaptive labelling workflow step by step</p>",
        unsafe_allow_html=True,
    )
    st.markdown("")

    # Route to current stage
    current_stage = st.session_state.get("stage", 1)
    renderer = STAGE_RENDERERS.get(current_stage)

    if renderer:
        renderer()
    else:
        st.error(f"Unknown stage: {current_stage}")


if __name__ == "__main__":
    main()
