"""
Page 3 — My Learning Over Time
% correct vs. confidence across the assessment time points.
"""

import streamlit as st
import plotly.graph_objects as go
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import auth
from data import ANCHORING_CONCEPTS, ITEMS, TIME_POINTS, get_data
from theme import (
    inject_css, page_header, sidebar_about, apply_plotly_theme,
    CC_COLOR, AC_COLOR, TEXT, TEXT_MUTED,
)

st.set_page_config(page_title="My Learning Over Time", page_icon=None, layout="wide")
auth.require_login()
inject_css()

page_header(
    "My Learning Over Time",
    "Compare how correct and how confident your answers were across the assessment time points.",
)

df, _ = get_data()


def items_for(ac_names):
    """All item ids belonging to the given Anchoring Concepts."""
    ids = []
    for ac in ac_names:
        if ac in ANCHORING_CONCEPTS:
            ids += [i for i in ANCHORING_CONCEPTS[ac]["items"] if i in ITEMS]
    return ids


def summarize(ac_names):
    """(% correct, % confidence) for a group of Anchoring Concepts, or None
    for either value when there is no data. Confidence is the 1-5 average
    shown as a percent of the maximum rating (5)."""
    sub = df[df["item_id"].isin(items_for(ac_names))]
    if sub.empty:
        return None, None
    correct = sub["cc_pct"].dropna()
    conf = sub["conf_mean"].dropna()
    return (
        round(correct.mean()) if len(correct) else None,
        round(conf.mean() / 5 * 100) if len(conf) else None,
    )


# Only time points that have data are shown. Nothing is filled in.
labels, correct_vals, confidence_vals = [], [], []
for tp, acs in TIME_POINTS.items():
    c, f = summarize(acs)
    if c is None and f is None:
        continue
    labels.append(tp)
    correct_vals.append(c)
    confidence_vals.append(f)

if not labels:
    st.info("No assessment data is available yet.")
    st.stop()

# ── Grouped bar chart ─────────────────────────────────────────────────────────
st.markdown("### % Correct vs. % Confidence")
st.caption(
    "Each pair of bars shows the percent of correct answers next to your average "
    "confidence (rated 1 to 5) shown as a percent of the maximum rating."
)

fig = go.Figure()
for name, values, color in [
    ("% Correct", correct_vals, CC_COLOR),
    ("% Confidence", confidence_vals, AC_COLOR),
]:
    fig.add_trace(go.Bar(
        name=name,
        x=labels,
        y=values,
        marker_color=color,
        text=[f"{v}%" if v is not None else "" for v in values],
        textposition="outside",
        textfont=dict(color=TEXT),
        hovertemplate=f"<b>%{{x}}</b><br>{name}: %{{y}}%<extra></extra>",
    ))

apply_plotly_theme(fig)
fig.update_layout(
    barmode="group",
    height=380,
    margin=dict(l=0, r=0, t=20, b=60),
    yaxis=dict(range=[0, 110], title="Percent"),
    legend=dict(orientation="h", y=-0.25, x=0.3),
)
st.plotly_chart(fig, use_container_width=True)

st.markdown(
    f"""
    <div class="card">
        <p style="color:{TEXT_MUTED}; font-size:0.85rem; line-height:1.6; margin:0;">
            Look for places where confidence sits well above correctness. This may signal times when an alternate conception feels convincing but is not the most scientifically accurate response. Additionally, look to see that both confidence and correctness are increasing across sequential time points. If this is not true for you, take a look at some of the tailored learning resources or ask your Instructor/TA for guidance.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

sidebar_about()