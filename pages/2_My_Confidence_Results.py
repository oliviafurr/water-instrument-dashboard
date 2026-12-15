"""
Page 2 — My Confidence Results
Students' metacognitive calibration: how their confidence aligns with their actual performance.
"""

import streamlit as st
import plotly.graph_objects as go
import numpy as np
import sys
import os
from data import ANCHORING_CONCEPTS, TIME_POINTS, get_data

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import auth
from data import ANCHORING_CONCEPTS, get_data
from theme import (
    inject_css, page_header, sidebar_about, apply_plotly_theme,
    CC_COLOR, AC_COLOR, FLAG_COLOR, AC_FADED_COLOR, TEXT, TEXT_MUTED, BORDER, SURFACE, UNDERCONFIDENT_COLOR, CALIBRATED_LOW_COLOR
)

# Local accent for "warning" color (overconfident); kept here so theme.py stays focused.
WARN_COLOR = "#FFBF47"

st.set_page_config(page_title="My Confidence Results", page_icon=None, layout="wide")
auth.require_login()
inject_css()

page_header(
    "My Confidence Results",
    "How well does student confidence align with their actual performance?",
)

st.markdown(
    f"""
    <div class="card">
        <p style="color:{TEXT}; font-size:0.9rem; line-height:1.6; margin:0;">
            Confidence ratings collected alongside the Water Instrument let you examine
            your metacognitive calibration. Areas where you are
            <strong style="color:{FLAG_COLOR};">overconfident</strong>
            (high confidence and a wrong answer) are good places to focus your learning because there is a misalignment between your confidence and actual performance.
            Areas where you are
            <strong style="color:{UNDERCONFIDENT_COLOR};">underconfident</strong> in correct answers
            may benefit from explicit reinforcement of what you already know.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

df, _ = get_data()

# Only Anchoring Concepts with both correctness and confidence data are shown.
# No placeholder values are filled in for the others.
ac_short = []
ac_code = []
actual_pct_correct = []
avg_confidence = []

for ac_name, ac_info in ANCHORING_CONCEPTS.items():
    ac_df = df[df["item_id"].isin(ac_info["items"])]
    correct_vals = ac_df["cc_pct"].dropna()
    conf_vals = ac_df["conf_mean"].dropna()
    if correct_vals.empty or conf_vals.empty:
        continue
    # Descriptive title (e.g. "Atoms") instead of the AC number
    ac_short.append(ac_name.split(": ")[1])
    ac_code.append(ac_name.split(": ")[0])
    actual_pct_correct.append(round(correct_vals.mean(), 1))
    avg_confidence.append(round(conf_vals.mean(), 2))

if not ac_short:
    st.info("No confidence data is available yet.")
    st.stop()

pct_correct = np.array(actual_pct_correct)
avg_confidence = np.array(avg_confidence)

# Calibration gap: confidence - (pct_correct/20). Positive = overconfident.
calibration_gap = avg_confidence - (pct_correct / 20)

# ── Summary charts ────────────────────────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.markdown("### Average confidence by AC")
    fig_conf = go.Figure(go.Bar(
        x=ac_short,
        y=avg_confidence,
        marker_color=[
            FLAG_COLOR if c > 4.0 else (WARN_COLOR if c > 3.5 else CC_COLOR)
            for c in avg_confidence
        ],
        text=[f"{c:.1f}" for c in avg_confidence],
        textposition="outside",
        textfont=dict(color=TEXT),
        hovertemplate="<b>%{x}</b><br>Avg confidence: %{y:.2f}/5<extra></extra>",
    ))
    apply_plotly_theme(fig_conf)
    fig_conf.update_layout(
        height=320,
        margin=dict(l=0, r=0, t=10, b=50),
        yaxis=dict(range=[0, 5.5], title="Avg. confidence (1 to 5)"),
        xaxis=dict(tickangle=-30),
        showlegend=False,
    )
    st.plotly_chart(fig_conf, use_container_width=True)

    # Interpretive blurb
    top_conf = int(np.argmax(avg_confidence))
    low_conf = int(np.argmin(avg_confidence))
    st.markdown(
        f"<p style='color:{TEXT_MUTED}; font-size:0.83rem; line-height:1.5; "
        f"margin:-0.25rem 0 0 0;'>"
        f"You felt most confident in <strong style='color:{TEXT};'>"
        f"{ac_short[top_conf]}</strong> ({avg_confidence[top_conf]:.1f}/5) and "
        f"least confident in <strong style='color:{TEXT};'>{ac_short[low_conf]}</strong> "
        f"({avg_confidence[low_conf]:.1f}/5). High confidence does not always mean high "
        f"performance, see the calibration map below."
        f"</p>",
        unsafe_allow_html=True,
    )

with col2:
    st.markdown("### % correct by AC")
    fig_pct = go.Figure(go.Bar(
        x=ac_short,
        y=pct_correct,
        marker_color=[
            CC_COLOR if p > 65 else (WARN_COLOR if p > 50 else FLAG_COLOR)
            for p in pct_correct
        ],
        text=[f"{p:.0f}%" for p in pct_correct],
        textposition="outside",
        textfont=dict(color=TEXT),
        hovertemplate="<b>%{x}</b><br>% correct: %{y:.1f}%<extra></extra>",
    ))
    apply_plotly_theme(fig_pct)
    fig_pct.update_layout(
        height=320,
        margin=dict(l=0, r=0, t=10, b=50),
        yaxis=dict(range=[0, 105], title="% correct"),
        xaxis=dict(tickangle=-30),
        showlegend=False,
    )
    st.plotly_chart(fig_pct, use_container_width=True)

    # Interpretive blurb
    top_pct = int(np.argmax(pct_correct))
    low_pct = int(np.argmin(pct_correct))
    st.markdown(
        f"<p style='color:{TEXT_MUTED}; font-size:0.83rem; line-height:1.5; "
        f"margin:-0.25rem 0 0 0;'>"
        f"You performed best in <strong style='color:{TEXT};'>"
        f"{ac_short[top_pct]}</strong> ({pct_correct[top_pct]:.0f}%) and weakest in "
        f"<strong style='color:{TEXT};'>{ac_short[low_pct]}</strong> "
        f"({pct_correct[low_pct]:.0f}%). The Anchoring Concept Trends page can show you "
        f"which specific questions drove these numbers."
        f"</p>",
        unsafe_allow_html=True,
    )

# ── Calibration scatter ───────────────────────────────────────────────────────
st.markdown("### Calibration map: confidence vs. performance")

st.markdown(
    f"""
    <div class="legend-row">
        <span><span class="legend-dot" style="background:{CC_COLOR};"></span> Calibrated high </span>
        <span><span class="legend-dot" style="background:{FLAG_COLOR};"></span> Overconfident</span>
        <span><span class="legend-dot" style="background:{UNDERCONFIDENT_COLOR};"></span> Underconfident</span>
        <span><span class="legend-dot" style="background:{CALIBRATED_LOW_COLOR};"></span> Calibrated low </span>
    </div>
    """,
    unsafe_allow_html=True,
)


# Quadrant thresholds sit at the midpoints of the chart so the four quadrants
# are equal in size: confidence midpoint = 3 (Likert 1..5), performance
# midpoint = 50%. Anything to the upper-right of the dashed lines is
# "well calibrated"; lower-right is "overconfident".
CONF_MID = 3.0
PCT_MID = 50.0
X_MIN, X_MAX = 1.0, 5.0
Y_MIN, Y_MAX = 0.0, 100.0


def get_quadrant_color(conf, pct):
    high_conf = conf > CONF_MID
    high_pct = pct > PCT_MID
    if high_conf and high_pct:
        return CC_COLOR
    if high_conf and not high_pct:
        return FLAG_COLOR
    if not high_conf and high_pct:
        return UNDERCONFIDENT_COLOR
    return CALIBRATED_LOW_COLOR


colors = [get_quadrant_color(c, p) for c, p in zip(avg_confidence, pct_correct)]

fig_scatter = go.Figure()

# Quadrant tinting (each rectangle is half-width by half-height of the chart)
fig_scatter.add_shape(type="rect", x0=X_MIN, y0=PCT_MID, x1=CONF_MID, y1=Y_MAX,
                     fillcolor="rgba(77,168,255,0.07)", line_width=0)
fig_scatter.add_shape(type="rect", x0=CONF_MID, y0=PCT_MID, x1=X_MAX, y1=Y_MAX,
                     fillcolor="rgba(61,220,151,0.07)", line_width=0)
fig_scatter.add_shape(type="rect", x0=CONF_MID, y0=Y_MIN, x1=X_MAX, y1=PCT_MID,
                     fillcolor="rgba(255,107,107,0.07)", line_width=0)

fig_scatter.add_trace(go.Scatter(
    x=avg_confidence,
    y=pct_correct,
    mode="markers+text",
    text=ac_code,
    customdata=ac_short,
    textposition="top center",
    textfont=dict(color=TEXT),
    marker=dict(color=colors, size=16, line=dict(width=1.5, color=SURFACE)),
    hovertemplate="<b>%{text}: %{customdata}</b><br>Avg confidence: %{x:.2f}/5<br>% correct: %{y:.1f}%<extra></extra>",
))

# Quadrant labels positioned at each quadrant's center.
fig_scatter.add_annotation(x=2.0, y=75, text="Underconfident", showarrow=False,
                           font=dict(size=11, color=UNDERCONFIDENT_COLOR), opacity=0.8)
fig_scatter.add_annotation(x=4.0, y=75, text="Calibrated High", showarrow=False,
                           font=dict(size=11, color=CC_COLOR), opacity=0.8)
fig_scatter.add_annotation(x=4.0, y=25, text="Overconfident", showarrow=False,
                           font=dict(size=11, color=FLAG_COLOR), opacity=0.8)
fig_scatter.add_annotation(x=2.0, y=25, text="Calibrated Low", showarrow=False,
                           font=dict(size=11, color=CALIBRATED_LOW_COLOR), opacity=0.8)                        

apply_plotly_theme(fig_scatter)
fig_scatter.update_layout(
    height=400,
    margin=dict(l=20, r=20, t=20, b=40),
    xaxis=dict(title="Average confidence (1 to 5)", range=[X_MIN, X_MAX]),
    yaxis=dict(title="% correct", range=[Y_MIN, Y_MAX]),
    shapes=[
        dict(type="line", x0=CONF_MID, x1=CONF_MID, y0=Y_MIN, y1=Y_MAX,
             line=dict(color=BORDER, dash="dash", width=1.5)),
        dict(type="line", x0=X_MIN, x1=X_MAX, y0=PCT_MID, y1=PCT_MID,
             line=dict(color=BORDER, dash="dash", width=1.5)),
    ],
    showlegend=False,
)
st.plotly_chart(fig_scatter, use_container_width=True)

# Interpretive blurb
overconfident = [
    ac_short[i] for i in range(len(ac_short))
    if avg_confidence[i] > CONF_MID and pct_correct[i] < PCT_MID
]
underconfident = [
    ac_short[i] for i in range(len(ac_short))
    if avg_confidence[i] <= CONF_MID and pct_correct[i] >= PCT_MID
]

if overconfident:
    overconf_phrase = (
        f"<strong style='color:{FLAG_COLOR};'>{', '.join(overconfident)}</strong> "
        f"{'falls' if len(overconfident) == 1 else 'fall'} in the overconfident "
        f"quadrant. You may be more confident than the data suggests; "
        f"addressing alternate conceptions in {'this area' if len(overconfident) == 1 else 'these areas'} "
        f"may have a larger impact on your understanding."
    )
else:
    overconf_phrase = (
        "No concepts fall in the overconfident quadrant. When you confidently hold alternate "
        "conceptions, it is important to address them."
    )

if underconfident:
    underconf_phrase = (
        f" You are <strong style='color:{UNDERCONFIDENT_COLOR};'>underconfident</strong> in "
        f"{', '.join(underconfident)}, where reinforcing what you already know may pay off."
    )
else:
    underconf_phrase = ""

st.markdown(
    f"<p style='color:{TEXT_MUTED}; font-size:0.83rem; line-height:1.5; "
    f"margin:-0.25rem 0 0 0;'>{overconf_phrase}{underconf_phrase}</p>",
    unsafe_allow_html=True,
)

# ── Calibration gap bar ───────────────────────────────────────────────────────
st.markdown("### Calibration gap by AC")
st.caption(
    "Positive bars mean you are more confident than accurate. "
    "Negative bars mean you are underconfident."
)

gap_colors = [
    FLAG_COLOR if g > 0.3 else (WARN_COLOR if g > 0 else UNDERCONFIDENT_COLOR)
    for g in calibration_gap
]

fig_gap = go.Figure(go.Bar(
    x=ac_short,
    y=calibration_gap,
    marker_color=gap_colors,
    text=[f"{g:+.2f}" for g in calibration_gap],
    textposition="outside",
    textfont=dict(color=TEXT),
    hovertemplate="<b>%{x}</b><br>Calibration gap: %{y:+.2f}<extra></extra>",
))
fig_gap.add_hline(y=0, line_dash="solid", line_color=BORDER, line_width=1)
apply_plotly_theme(fig_gap)
fig_gap.update_layout(
    height=280,
    margin=dict(l=0, r=0, t=10, b=50),
    yaxis=dict(title="Confidence minus expected score"),
    xaxis=dict(tickangle=-30),
    showlegend=False,
)
st.plotly_chart(fig_gap, use_container_width=True)

# Interpretive blurb
gap_max_idx = int(np.argmax(calibration_gap))
gap_min_idx = int(np.argmin(calibration_gap))
max_gap = float(calibration_gap[gap_max_idx])
min_gap = float(calibration_gap[gap_min_idx])

if max_gap > 0:
    over_phrase = (
        f"The largest overconfidence gap is in <strong style='color:{TEXT};'>"
        f"{ac_short[gap_max_idx]}</strong> ({max_gap:+.2f}). "
    )
else:
    over_phrase = "No concept shows net overconfidence. "

if min_gap < 0:
    under_phrase = (
        f"The largest underconfidence gap is in <strong style='color:{TEXT};'>"
        f"{ac_short[gap_min_idx]}</strong> ({min_gap:+.2f}). "
    )
else:
    under_phrase = ""

st.markdown(
    f"<p style='color:{TEXT_MUTED}; font-size:0.83rem; line-height:1.5; "
    f"margin:-0.25rem 0 0 0;'>"
    f"{over_phrase}{under_phrase}"
    f"Positive gaps deserve more attention than negative ones, since "
    f"when you are wrong-but-confident, you may not realize it and may struggle to identify study targets."
    f"</p>",
    unsafe_allow_html=True,
)

# ── Confidence distribution: correct vs. incorrect responses ─────────────────
CONF_SHADES = ["#E3EAF4", "#BDCDE3", "#8CA9CB", "#527BAB", "#264870"]
CONF_LABEL_COLORS = ["#264870", "#264870", "#264870", "#FFFFFF", "#FFFFFF"]


def _sum_counts(cells):
    """Add up the {1..5: count} dictionaries from a column of the data."""
    total = {k: 0 for k in range(1, 6)}
    for cell in cells:
        if isinstance(cell, dict):
            for k in range(1, 6):
                total[k] += cell.get(k, 0)
    return total


st.markdown("### Confidence in correct vs. incorrect responses")

if "conf_correct_counts" not in df.columns:
    st.info("Confidence breakdowns are not available for demo data.")

else:
    view_mode = st.radio(
        "View by",
        ["Anchoring Concept", "Assessment Time Point"],
        horizontal=True,
        key="conf_dist_mode",
    )

    if view_mode == "Anchoring Concept":
        selected_label = st.selectbox(
            "Choose an Anchoring Concept",
            list(ANCHORING_CONCEPTS.keys()),
            key="conf_dist_ac",
        )
        dist_acs = [selected_label]

    else:
        selected_label = st.selectbox(
            "Choose an Assessment Time Point",
            list(TIME_POINTS.keys()),
            key="conf_dist_tp",
        )
        dist_acs = [
            n for n in TIME_POINTS[selected_label]
            if n in ANCHORING_CONCEPTS
        ]
        st.caption("Includes: " + ", ".join(dist_acs))

    # Build the response counts for the selected concept(s).
    dist_items = [
        i
        for n in dist_acs
        for i in ANCHORING_CONCEPTS[n]["items"]
    ]

    dist_rows = df[df["item_id"].isin(dist_items)]

    correct_counts = _sum_counts(
        dist_rows["conf_correct_counts"]
    )
    incorrect_counts = _sum_counts(
        dist_rows["conf_incorrect_counts"]
    )

    # Define groups OUTSIDE the conditional branches.
    groups = [
        ("Correct responses", correct_counts),
        ("Incorrect responses", incorrect_counts),
    ]

    # Build chart.
    fig_dist = go.Figure()

    for level in range(1, 6):
        pcts, counts = [], []

        for _, c in groups:
            total = sum(c.values())
            pcts.append(
                c[level] / total * 100 if total else 0
            )
            counts.append(c[level])

        fig_dist.add_trace(go.Bar(
            name=str(level),
            y=[label for label, _ in groups],
            x=pcts,
            orientation="h",
            marker_color=CONF_SHADES[level - 1],
            text=[
                f"{p:.0f}%" if p >= 5 else ""
                for p in pcts
            ],
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(color=CONF_LABEL_COLORS[level - 1]),
            customdata=counts,
            hovertemplate=(
                f"<b>%{{y}}</b><br>"
                f"Confidence {level}: %{{x:.0f}}% "
                f"(%{{customdata}} responses)<extra></extra>"
            ),
        ))

    # Identify rows with no responses.
    for label, c in groups:
        if sum(c.values()) == 0:
            fig_dist.add_annotation(
                x=50,
                y=label,
                showarrow=False,
                text=f"No {label.lower()} in this selection",
                font=dict(color=TEXT_MUTED, size=12),
            )

    apply_plotly_theme(fig_dist)

    fig_dist.update_layout(
        barmode="stack",
        height=200,
        margin=dict(l=0, r=0, t=10, b=10),
        xaxis=dict(range=[0, 100], visible=False),
        yaxis=dict(autorange="reversed", title=None),
        showlegend=False,
        bargap=0.35,
    )

    st.plotly_chart(fig_dist, use_container_width=True)

    # Legend: five colored segments, 1 (lowest) to 5 (highest).
    legend_segments = "".join(
        f'<div style="flex:1; text-align:center;">'
        f'<div style="height:12px; border-radius:6px; background:{CONF_SHADES[i]};"></div>'
        f'<div style="color:{TEXT_MUTED}; font-size:0.9rem; margin-top:4px;">{i + 1}</div>'
        f'</div>'
        for i in range(5)
    )

    st.markdown(
        f'<div style="display:flex; gap:6px;">{legend_segments}</div>'
        f'<div style="display:flex; justify-content:space-between; '
        f'color:{TEXT_MUTED}; font-size:0.85rem; margin-top:4px;">'
        f'<span>Lowest confidence</span>'
        f'<span>Highest confidence</span></div>',
        unsafe_allow_html=True,
    )

    n_correct = sum(correct_counts.values())
    n_incorrect = sum(incorrect_counts.values())

    st.caption(
        f"Based on {n_correct} correct and {n_incorrect} incorrect "
        f"responses in this selection."
    )


st.markdown(
    f"""
    <div class="card">
        <p style="color:{TEXT}; font-size:0.85rem; line-height:1.6; margin:0;">
            <strong>Where to focus:</strong> Anchoring Concepts where you are
            consistently <strong style="color:{FLAG_COLOR};">overconfident</strong> are
            the highest-priority targets.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

sidebar_about()
