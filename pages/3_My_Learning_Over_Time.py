"""
Page 3 — My Learning Over Time
% correct vs. % confidence across the three assessment time points.
"""

import streamlit as st
import plotly.graph_objects as go
import numpy as np
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import auth
from data import ANCHORING_CONCEPTS, get_data
from theme import (
    inject_css, page_header, data_banner, sidebar_about, apply_plotly_theme,
    CC_COLOR, AC_COLOR, TEXT, TEXT_MUTED,
)

st.set_page_config(page_title="Confidence Results", page_icon=None, layout="wide")
auth.require_login()
inject_css()

page_header(
    "My Confidence Results",
    "Compare how correct and how confident your answers were across the three assessment time points.",
)

df, is_real = get_data()
data_banner(df, is_real)

TIME_POINTS = ["Assessment Time Point 1", "Assessment Time Point 2", "Assessment Time Point 3", "Assessment Time Point 4"]
AC_NAMES = list(ANCHORING_CONCEPTS.keys())


# ── Data loading ──────────────────────────────────────────────────────────────
def load_timepoint_data():
    """Return (data, is_demo).

    data[ac_name][time_point] = {"correct": pct, "confidence": pct}
    A time point may be missing for an AC (or hold None) if that concept
    wasn't assessed then.

    TODO: replace the demo block with real values from your dataset.
    """
    rng = np.random.default_rng(55)
    data = {
        ac: {
            tp: {
                "correct": int(rng.integers(35, 85)),
                "confidence": int(rng.integers(40, 90)),
            }
            for tp in TIME_POINTS
        }
        for ac in AC_NAMES
    }
    return data, True


def series_for(data, selection: str, metric: str):
    """Values for one metric across the time points. For 'All', average the
    concepts that have a value at that time point."""
    values = []
    for tp in TIME_POINTS:
        if selection == "All Anchoring Concepts":
            vals = [
                data[ac][tp][metric]
                for ac in AC_NAMES
                if tp in data.get(ac, {}) and data[ac][tp].get(metric) is not None
            ]
            values.append(round(sum(vals) / len(vals)) if vals else None)
        else:
            values.append(data.get(selection, {}).get(tp, {}).get(metric))
    return values


data, is_demo = load_timepoint_data()

if is_demo:
    st.markdown(
        f"""
        <div style="background: rgba(255, 191, 71, 0.12);
                    border: 1px solid rgba(255, 191, 71, 0.55);
                    border-left: 4px solid #FFBF47;
                    border-radius: 8px; padding: 0.9rem 1.25rem; margin-bottom: 1.25rem;">
            <p style="color:{TEXT}; font-size:0.9rem; line-height:1.6; margin:0;">
                <strong style="color:#FFBF47;">Demo values.</strong>
                The numbers below are simulated until the multi-time-point data is connected.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ── Controls ──────────────────────────────────────────────────────────────────
selection = st.selectbox(
    "Anchoring Concept",
    ["All Anchoring Concepts"] + AC_NAMES,
)

correct_vals = series_for(data, selection, "correct")
confidence_vals = series_for(data, selection, "confidence")

# ── Grouped bar chart ─────────────────────────────────────────────────────────
st.markdown("### % Correct vs. % Confidence")
st.caption(
    "Each pair of bars shows the share of questions answered correctly next to "
    "how confident you reported being at that time point."
)

fig = go.Figure()
for name, values, color in [
    ("% Correct", correct_vals, CC_COLOR),
    ("% Confidence", confidence_vals, AC_COLOR),
]:
    fig.add_trace(go.Bar(
        name=name,
        x=TIME_POINTS,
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
    legend=dict(orientation="h", y=-0.22, x=0.3),
)
st.plotly_chart(fig, use_container_width=True)

st.markdown(
    f"""
    <div class="card">
        <p style="color:{TEXT_MUTED}; font-size:0.85rem; line-height:1.6; margin:0;">
            Look for time points where confidence sits well above correctness, which may
            signal an alternate conception that feels convincing, or where both rise
            together as understanding develops.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

sidebar_about()