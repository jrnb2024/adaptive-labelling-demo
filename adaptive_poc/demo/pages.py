"""
Page renderers for the adaptive labelling demo.

Each function renders one stage of the workflow.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List

import streamlit as st

from adaptive_poc.demo.components import (
    confidence_icon,
    render_category_distribution,
    render_confidence_bar,
    render_improvement_chart,
    render_metric_card,
    render_metrics_row,
    render_overlay_panel,
    render_product_card_view,
    render_review_rate_chart,
    render_stage_header,
)
from adaptive_poc.models import PipelineResult


# =============================================================================
# STAGE 1: Brand Onboarding
# =============================================================================

def render_stage_1():
    """Brand selection and catalogue loading."""
    render_stage_header(
        "Brand Onboarding",
        "Select a brand and load their product catalogue for labelling.",
        stage_num=1,
    )

    brands = ["ann_taylor", "country_road", "glassons", "jaked", "loft"]
    brand_labels = {
        "ann_taylor": "Ann Taylor (141 products)",
        "country_road": "Country Road (200 products)",
        "glassons": "Glassons (152 products)",
        "jaked": "Jaked (121 products)",
        "loft": "Loft (189 products)",
    }

    selected = st.selectbox(
        "Choose a brand to onboard:",
        brands,
        format_func=lambda x: brand_labels.get(x, x),
        key="brand_selector",
    )

    if selected and "all_products" in st.session_state:
        from adaptive_poc.data_loader import DataLoader
        loader = DataLoader()
        brand_products = loader.filter_by_brand(st.session_state["all_products"], selected)

        if brand_products:
            st.markdown(f"### {selected.replace('_', ' ').title()} — {len(brand_products)} products")

            # Show sample images
            st.markdown("#### Sample Products")
            cols = st.columns(4)
            for i, product in enumerate(brand_products[:8]):
                with cols[i % 4]:
                    img_url = product.get("image_url", "")
                    if img_url:
                        st.image(img_url, width=150)
                    st.caption(product.get("title", "")[:40])

            # Category distribution
            render_category_distribution(brand_products)

            # Brand DNA
            if st.session_state.get("brand_dna"):
                with st.expander("Brand DNA Insights"):
                    dna = st.session_state["brand_dna"]
                    profile = dna.get("profile", {})
                    if profile:
                        st.json(profile)

            # Load button
            st.markdown("---")
            if st.button("Load Catalogue & Start Labelling →", type="primary", use_container_width=True):
                st.session_state["brand"] = selected
                st.session_state["products"] = brand_products
                st.session_state["stage"] = 2
                st.rerun()


# =============================================================================
# STAGE 2: VLM Baseline
# =============================================================================

def render_stage_2():
    """VLM baseline results — show what the AI labelled."""
    render_stage_header(
        "VLM Baseline",
        f"AI has labelled {len(st.session_state.get('products', []))} products. "
        "Let's see how it did.",
        stage_num=2,
    )

    engine = st.session_state.get("engine")
    if not engine:
        st.error("No engine initialized. Go back to Stage 1.")
        return

    # Run baseline if not already done
    if "baseline_results" not in st.session_state:
        with st.spinner("Processing products through VLM pipeline..."):
            results, metrics = engine.run_vlm_baseline()
            st.session_state["baseline_results"] = results
            st.session_state["baseline_metrics"] = metrics

    results = st.session_state["baseline_results"]
    metrics = st.session_state["baseline_metrics"]

    # Metrics dashboard
    render_metrics_row(metrics)
    st.markdown("")

    # Category breakdown
    st.markdown("### Category Accuracy Breakdown")
    cat_stats = _compute_category_stats(results)
    _render_category_table(cat_stats)

    # Insight callout
    wrong_count = sum(1 for r in results if not r.category_correct)
    total = len(results)
    if wrong_count > 0:
        st.warning(
            f"The VLM got **{total - wrong_count}/{total}** categories right "
            f"({(total - wrong_count) / total:.0%}), but **{wrong_count} products** "
            f"have wrong categories. Let's review those."
        )
    else:
        st.success("All categories are correct! Let's review attribute quality.")

    # Product list (paginated)
    st.markdown("### All Products")
    _render_product_list(results, st.session_state["products"])

    # Next button
    st.markdown("---")
    if st.button("Review Categorisation →", type="primary", use_container_width=True):
        st.session_state["stage"] = 3
        st.rerun()


# =============================================================================
# STAGE 3: Category Review
# =============================================================================

def render_stage_3():
    """Category review — stylist corrects misclassified products."""
    render_stage_header(
        "Category Review",
        "Review products where the AI may have got the category wrong. "
        "Correct any mistakes.",
        stage_num=3,
    )

    results = st.session_state.get("baseline_results", [])
    products = st.session_state.get("products", [])
    engine = st.session_state.get("engine")

    if not results or not engine:
        st.error("No baseline results. Go back to Stage 2.")
        return

    # Build product lookup
    product_lookup = {p["product_id"]: p for p in products}

    # Split into wrong and correct
    wrong = [r for r in results if not r.category_correct]
    correct = [r for r in results if r.category_correct]

    # Initialise corrections in session state
    if "category_corrections" not in st.session_state:
        st.session_state["category_corrections"] = {}

    tab_review, tab_correct = st.tabs([
        f"Needs Review ({len(wrong)})",
        f"Looks Good ({len(correct)})",
    ])

    with tab_review:
        if not wrong:
            st.success("All categories look correct!")
        else:
            st.markdown(
                f"**{len(wrong)} products** have incorrect categories. "
                "Review and correct below."
            )

            # Get valid categories
            category_names = engine.get_category_names()

            for result in sorted(wrong, key=lambda r: r.category_confidence):
                product = product_lookup.get(result.product_id, {})
                title = product.get("title", "Untitled")
                image_url = product.get("image_url", "")
                icon = confidence_icon(result.category_confidence)

                with st.expander(
                    f"{icon} **{title}** | VLM: {result.final_category} → GT: {result.ground_truth_category}",
                    expanded=True,
                ):
                    col_img, col_fix = st.columns([1, 2])

                    with col_img:
                        if image_url:
                            st.image(image_url, width=200)
                        st.caption(f"ID: {result.product_id}")
                        st.markdown(f"Confidence: {result.category_confidence:.0%}")

                    with col_fix:
                        st.markdown(f"**VLM predicted:** ~~{result.final_category}~~")
                        st.markdown(f"**Ground truth:** **{result.ground_truth_category}**")

                        # Correction dropdown
                        current_correction = st.session_state["category_corrections"].get(
                            result.product_id, result.ground_truth_category
                        )

                        # Find index of current value
                        try:
                            default_idx = category_names.index(current_correction)
                        except ValueError:
                            default_idx = 0

                        corrected = st.selectbox(
                            "Correct category:",
                            category_names,
                            index=default_idx,
                            key=f"cat_fix_{result.product_id}",
                        )

                        st.session_state["category_corrections"][result.product_id] = corrected

            # Auto-apply GT for all wrong categories
            st.markdown("---")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Accept All Ground Truth Categories", use_container_width=True):
                    for result in wrong:
                        st.session_state["category_corrections"][result.product_id] = (
                            result.ground_truth_category
                        )
                    st.rerun()

    with tab_correct:
        st.markdown(f"**{len(correct)}** products have correct categories.")
        for result in correct[:20]:  # Show first 20
            product = product_lookup.get(result.product_id, {})
            st.markdown(
                f"✅ {product.get('title', '')[:50]} — **{result.final_category}** "
                f"({result.category_confidence:.0%})"
            )
        if len(correct) > 20:
            st.caption(f"... and {len(correct) - 20} more")

    # Commit button
    st.markdown("---")
    n_corrections = len(st.session_state.get("category_corrections", {}))
    if st.button(
        f"Commit {n_corrections} Category Corrections & Continue →",
        type="primary",
        use_container_width=True,
    ):
        # Apply corrections to engine
        engine.apply_category_corrections(st.session_state["category_corrections"])
        st.session_state["stage"] = 4
        st.rerun()


# =============================================================================
# STAGE 4: Attribute Review
# =============================================================================

def render_stage_4():
    """Attribute review — stylist reviews attributes by confidence level."""
    render_stage_header(
        "Attribute Review",
        "Review attributes by confidence level. Correct any mistakes to train the system.",
        stage_num=4,
    )

    engine = st.session_state.get("engine")
    if not engine:
        st.error("No engine. Go back.")
        return

    # Run corrected pass if not done
    if "pass1_results" not in st.session_state:
        with st.spinner("Applying corrections and re-scoring..."):
            results, metrics = engine.run_corrected_pass(pass_number=1)
            st.session_state["pass1_results"] = results
            st.session_state["pass1_metrics"] = metrics

    results = st.session_state["pass1_results"]
    metrics = st.session_state["pass1_metrics"]
    products = st.session_state.get("products", [])
    product_lookup = {p["product_id"]: p for p in products}

    # Updated metrics
    render_metrics_row(metrics)
    st.markdown("")

    # Initialise attribute corrections
    if "attribute_corrections" not in st.session_state:
        st.session_state["attribute_corrections"] = {}

    # Filter tabs
    tab_all, tab_high, tab_med, tab_low, tab_missing = st.tabs([
        "All Products",
        "High Confidence (≥0.8)",
        "Medium (0.5-0.8)",
        "Low (<0.5)",
        "Missing Attributes",
    ])

    # Only show uncorrected products (ones not yet corrected by category stage)
    uncorrected = [r for r in results if r.product_id not in engine._corrected_products
                   or r.product_id in st.session_state.get("category_corrections", {})]

    # Actually show ALL products for review, limit to 30 per tab
    display_results = results[:50]

    with tab_all:
        _render_attribute_review(display_results[:20], product_lookup, engine)

    with tab_high:
        high_conf = [r for r in display_results if _avg_confidence(r) >= 0.8]
        if high_conf:
            st.success(f"{len(high_conf)} products with high confidence — these look good.")
            _render_attribute_review(high_conf[:10], product_lookup, engine, collapsed=True)
        else:
            st.info("No high-confidence products.")

    with tab_med:
        med_conf = [r for r in display_results if 0.5 <= _avg_confidence(r) < 0.8]
        if med_conf:
            st.warning(f"{len(med_conf)} products with medium confidence — worth a look.")
            _render_attribute_review(med_conf[:15], product_lookup, engine)
        else:
            st.info("No medium-confidence products.")

    with tab_low:
        low_conf = [r for r in display_results if _avg_confidence(r) < 0.5]
        if low_conf:
            st.error(f"{len(low_conf)} products with low confidence — likely need correction.")
            _render_attribute_review(low_conf[:15], product_lookup, engine)
        else:
            st.success("No low-confidence products!")

    with tab_missing:
        missing = [r for r in display_results if _has_missing_attrs(r)]
        if missing:
            st.warning(f"{len(missing)} products have missing attributes.")
            for r in missing[:15]:
                product = product_lookup.get(r.product_id, {})
                missing_attrs = [
                    a for a in r.ground_truth_attributes
                    if a not in r.final_attributes
                ]
                st.markdown(
                    f"**{product.get('title', '')[:50]}** — "
                    f"Missing: {', '.join(missing_attrs)}"
                )
        else:
            st.success("No missing attributes!")

    # Commit button
    st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Auto-correct All from Ground Truth", use_container_width=True):
            auto_corrections = {}
            for r in results:
                if r.product_id not in engine._corrected_products:
                    attr_fixes = {}
                    for attr, gt_val in r.ground_truth_attributes.items():
                        vlm_val = r.final_attributes.get(attr, "")
                        if str(vlm_val).lower() != str(gt_val).lower():
                            attr_fixes[attr] = str(gt_val)
                    if attr_fixes:
                        auto_corrections[r.product_id] = attr_fixes
            st.session_state["attribute_corrections"] = auto_corrections
            st.success(f"Auto-corrected {len(auto_corrections)} products from ground truth.")

    with col2:
        n_attr_corrections = len(st.session_state.get("attribute_corrections", {}))
        if st.button(
            f"Commit Corrections & Generate Overlays →",
            type="primary",
            use_container_width=True,
        ):
            # Apply attribute corrections
            engine.apply_attribute_corrections(st.session_state.get("attribute_corrections", {}))

            # Also auto-correct everything else from GT (simulating thorough stylist)
            for r in results:
                if r.product_id not in engine._corrected_products:
                    gt = r.ground_truth_attributes
                    gt_cat = r.ground_truth_category
                    engine._corrected_products[r.product_id] = {
                        "category": gt_cat if gt_cat else r.final_category,
                        "attributes": dict(r.final_attributes),
                    }
                    for attr, gt_val in gt.items():
                        engine._corrected_products[r.product_id]["attributes"][attr] = gt_val

                        # Learn pattern
                        vlm_val = r.final_attributes.get(attr, "")
                        if str(vlm_val).lower() != str(gt_val).lower():
                            attr_key = (
                                gt_cat.lower(), attr,
                                str(vlm_val).lower(), str(gt_val).lower(),
                            )
                            engine._attribute_patterns[attr_key] = (
                                engine._attribute_patterns.get(attr_key, 0) + 1
                            )

            st.session_state["stage"] = 5
            st.session_state["incremental_pass"] = 2
            st.rerun()


# =============================================================================
# STAGE 5: Incremental Batches
# =============================================================================

def render_stage_5():
    """Incremental batches — show review rate dropping."""
    engine = st.session_state.get("engine")
    if not engine:
        st.error("No engine. Go back.")
        return

    current_pass = st.session_state.get("incremental_pass", 2)

    render_stage_header(
        "Incremental Batches",
        f"Pass {current_pass}: New products arriving. "
        f"The system uses learned patterns to reduce review effort.",
        stage_num=5,
    )

    # Run incremental batch if not already done for this pass
    pass_key = f"incr_results_{current_pass}"
    if pass_key not in st.session_state:
        with st.spinner(f"Processing batch {current_pass}..."):
            results, metrics, overlay_apps = engine.run_incremental_batch(current_pass)
            st.session_state[pass_key] = results
            st.session_state[f"incr_metrics_{current_pass}"] = metrics
            st.session_state[f"incr_overlays_{current_pass}"] = overlay_apps

    results = st.session_state[pass_key]
    metrics = st.session_state[f"incr_metrics_{current_pass}"]
    overlay_apps = st.session_state.get(f"incr_overlays_{current_pass}", [])

    # Key metrics
    render_metrics_row(metrics)
    st.markdown("")

    # Comparison with previous
    all_metrics = engine.pass_metrics
    if len(all_metrics) >= 2:
        prev = all_metrics[-2]
        curr = all_metrics[-1]

        col1, col2, col3 = st.columns(3)
        with col1:
            delta = curr.f1 - prev.f1
            st.metric("F1 Score", f"{curr.f1:.1f}%", f"{delta:+.1f}pp")
        with col2:
            prev_rate = getattr(prev, 'review_rate', 100)
            curr_rate = getattr(curr, 'review_rate', 100)
            st.metric("Review Rate", f"{curr_rate:.0f}%",
                       f"{curr_rate - prev_rate:+.0f}pp",
                       delta_color="inverse")
        with col3:
            st.metric("Products Corrected",
                       getattr(curr, 'corrected_products', 0),
                       f"+{getattr(curr, 'new_products', 0)} new")

    # Charts
    col_chart1, col_chart2 = st.columns(2)
    with col_chart1:
        render_improvement_chart(all_metrics)
    with col_chart2:
        render_review_rate_chart(all_metrics)

    # Overlay applications
    if overlay_apps:
        with st.expander(f"Overlay Applications ({len(overlay_apps)} auto-corrections)", expanded=True):
            for app in overlay_apps[:20]:
                st.markdown(
                    f"**{app.get('product_title', '')[:40]}** — "
                    f"`{app.get('field', '')}`: "
                    f"*{app.get('original', '')}* → **{app.get('override', '')}** "
                    f"({app.get('gate', '')})"
                )

    # Overlay panel
    overlay_summary = engine.get_overlay_summary()
    render_overlay_panel(overlay_summary)

    # Next batch / Summary
    st.markdown("---")

    max_batches = len(engine.batches)
    col1, col2 = st.columns(2)

    with col1:
        if current_pass < max_batches:
            if st.button(
                f"Run Next Batch (Pass {current_pass + 1}) →",
                type="primary",
                use_container_width=True,
            ):
                st.session_state["incremental_pass"] = current_pass + 1
                st.rerun()

    with col2:
        if st.button("View Summary & Insights →", use_container_width=True):
            st.session_state["stage"] = 6
            st.rerun()


# =============================================================================
# STAGE 6: Summary & Insights
# =============================================================================

def render_stage_6():
    """Final summary with improvement curves and insights."""
    engine = st.session_state.get("engine")
    if not engine:
        st.error("No engine. Go back.")
        return

    render_stage_header(
        "Summary & Insights",
        "The complete picture — how adaptive labelling reduced review effort.",
        stage_num=6,
    )

    all_metrics = engine.pass_metrics

    if not all_metrics:
        st.warning("No metrics available. Complete earlier stages first.")
        return

    first = all_metrics[0]
    last = all_metrics[-1]

    # Hero metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_metric_card("F1 Improvement",
                           f"+{last.f1 - first.f1:.1f}pp",
                           "metric-card-green")
    with col2:
        first_rate = getattr(first, 'review_rate', 100)
        last_rate = getattr(last, 'review_rate', 0)
        render_metric_card("Review Rate",
                           f"{first_rate:.0f}% → {last_rate:.0f}%",
                           "metric-card-green" if last_rate < 30 else "metric-card-amber")
    with col3:
        render_metric_card("Products Corrected",
                           f"{getattr(last, 'corrected_products', 0)}",
                           "metric-card")
    with col4:
        overlay_summary = engine.get_overlay_summary()
        render_metric_card("Overlay Rules",
                           f"{overlay_summary.get('total_entries', 0)}",
                           "metric-card")

    st.markdown("")

    # Charts
    col_chart1, col_chart2 = st.columns(2)
    with col_chart1:
        render_improvement_chart(all_metrics)
    with col_chart2:
        render_review_rate_chart(all_metrics)

    # Pass-by-pass summary table
    st.markdown("### Pass-by-Pass Summary")
    curve = engine.get_improvement_curve()
    if curve:
        import pandas as pd
        df = pd.DataFrame(curve)
        cols_to_show = ["pass", "f1", "recall", "precision", "category_accuracy",
                        "queue_size", "review_rate", "corrected_products"]
        available_cols = [c for c in cols_to_show if c in df.columns]
        st.dataframe(df[available_cols], use_container_width=True, hide_index=True)

    # Overlay summary
    st.markdown("### Learned Overlays")
    render_overlay_panel(engine.get_overlay_summary())

    # Narrative
    st.markdown("---")
    st.markdown("### Key Takeaways")
    st.markdown(f"""
    - **Starting point**: The VLM achieved **{first.f1:.1f}% F1** on the initial batch
      with 100% of products requiring human review.
    - **After corrections**: Stylist reviewed the catalogue, correcting categories and attributes.
      The system learned **{len(engine._category_patterns)} category patterns** and
      **{len(engine._attribute_patterns)} attribute patterns**.
    - **Incremental improvement**: Over **{len(all_metrics)} passes**, the system applied
      learned patterns to new products automatically.
    - **Final state**: F1 reached **{last.f1:.1f}%** with only
      **{getattr(last, 'review_rate', 0):.0f}%** of products needing review.
    - **Overlay rules**: {overlay_summary.get('total_entries', 0)} reusable rules were
      generated from correction patterns, enabling the system to self-improve.
    """)

    # Restart button
    st.markdown("---")
    if st.button("Start New Brand →", use_container_width=True):
        # Clear session state
        for key in list(st.session_state.keys()):
            if key not in ("all_products", "ontology"):
                del st.session_state[key]
        st.session_state["stage"] = 1
        st.rerun()


# =============================================================================
# HELPERS
# =============================================================================

def _compute_category_stats(results: List[PipelineResult]) -> List[Dict]:
    """Compute per-category accuracy stats."""
    stats = {}
    for r in results:
        cat = r.ground_truth_category or r.final_category
        if cat not in stats:
            stats[cat] = {"category": cat, "total": 0, "correct": 0, "avg_conf": 0.0}
        stats[cat]["total"] += 1
        if r.category_correct:
            stats[cat]["correct"] += 1
        stats[cat]["avg_conf"] += r.category_confidence

    for s in stats.values():
        s["accuracy"] = s["correct"] / s["total"] * 100 if s["total"] else 0
        s["avg_conf"] = s["avg_conf"] / s["total"] if s["total"] else 0

    return sorted(stats.values(), key=lambda x: -x["total"])


def _render_category_table(cat_stats: List[Dict]):
    """Render category accuracy table."""
    import pandas as pd
    df = pd.DataFrame(cat_stats)
    if not df.empty:
        df["accuracy"] = df["accuracy"].round(1).astype(str) + "%"
        df["avg_conf"] = (df["avg_conf"] * 100).round(1).astype(str) + "%"
        st.dataframe(
            df[["category", "total", "correct", "accuracy", "avg_conf"]],
            use_container_width=True,
            hide_index=True,
        )


def _render_product_list(results: List[PipelineResult], products: List[Dict]):
    """Render paginated product list."""
    product_lookup = {p["product_id"]: p for p in products}
    items_per_page = 10

    total_pages = max(1, (len(results) + items_per_page - 1) // items_per_page)
    page = st.number_input("Page", min_value=1, max_value=total_pages, value=1,
                           key="product_list_page")

    start = (page - 1) * items_per_page
    end = start + items_per_page

    for result in results[start:end]:
        product = product_lookup.get(result.product_id, {})
        render_product_card_view(product, result)


def _render_attribute_review(
    results: List[PipelineResult],
    product_lookup: Dict,
    engine,
    collapsed: bool = False,
):
    """Render attribute review cards with correction interface."""
    for result in results:
        product = product_lookup.get(result.product_id, {})
        title = product.get("title", "Untitled")
        image_url = product.get("image_url", "")
        icon = confidence_icon(_avg_confidence(result))

        with st.expander(
            f"{icon} **{title}** | {result.final_category}",
            expanded=not collapsed,
        ):
            col_img, col_attrs = st.columns([1, 2])

            with col_img:
                if image_url:
                    st.image(image_url, width=180)
                st.caption(f"ID: {result.product_id}")
                if result.category_correct:
                    st.markdown(f"Category: **{result.final_category}** ✅")
                else:
                    st.markdown(f"Category: ~~{result.final_category}~~ → "
                                f"**{result.ground_truth_category}** ❌")

            with col_attrs:
                gt_attrs = result.ground_truth_attributes

                for attr in sorted(set(list(result.final_attributes.keys()) + list(gt_attrs.keys()))):
                    vlm_val = result.final_attributes.get(attr)
                    gt_val = gt_attrs.get(attr)
                    conf = result.final_confidences.get(attr, 0.0)

                    col_icon, col_name, col_val, col_conf = st.columns([0.3, 1.5, 2, 0.5])

                    with col_icon:
                        if vlm_val is None:
                            st.markdown("🔴")
                        elif gt_val and str(vlm_val).lower() == str(gt_val).lower():
                            st.markdown("✅")
                        elif gt_val:
                            st.markdown("❌")
                        else:
                            st.markdown(confidence_icon(conf))

                    with col_name:
                        st.markdown(f"**{attr.replace('_', ' ').title()}**")

                    with col_val:
                        if vlm_val is None:
                            st.markdown(f"*missing* (GT: {gt_val})")
                        elif gt_val and str(vlm_val).lower() != str(gt_val).lower():
                            st.markdown(f"~~{vlm_val}~~ → **{gt_val}**")
                        else:
                            st.markdown(str(vlm_val))

                    with col_conf:
                        if conf > 0:
                            st.markdown(f"`{conf:.0%}`")


def _avg_confidence(result: PipelineResult) -> float:
    """Average confidence across all attributes."""
    confs = list(result.final_confidences.values())
    return sum(confs) / len(confs) if confs else 0.5


def _has_missing_attrs(result: PipelineResult) -> bool:
    """Check if result has missing attributes (in GT but not in VLM)."""
    for attr in result.ground_truth_attributes:
        if attr not in result.final_attributes:
            return True
    return False
