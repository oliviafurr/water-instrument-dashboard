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

# ── % correct vs. % confidence by Anchoring Concept ──────────────────────────
correct_pct = [round(p) for p in pct_correct]
confidence_pct = [round(c / 5 * 100) for c in avg_confidence]  # 1-5 rating as % of max

st.markdown("### % Correct vs. % Confidence by Anchoring Concept")
st.caption(
    "Each pair of bars shows the percent of correct answers next to your average "
    "confidence (rated 1 to 5) shown as a percent of the maximum rating."
)

fig_cmp = go.Figure()
for name, values, color in [
    ("% Correct", correct_pct, CC_COLOR),
    ("% Confidence", confidence_pct, AC_COLOR),
]:
    fig_cmp.add_trace(go.Bar(
        name=name,
        x=ac_short,
        y=values,
        marker_color=color,
        text=[f"{v}%" for v in values],
        textposition="outside",
        textfont=dict(color=TEXT),
        hovertemplate=f"<b>%{{x}}</b><br>{name}: %{{y}}%<extra></extra>",
    ))

apply_plotly_theme(fig_cmp)
fig_cmp.update_layout(
    barmode="group",
    height=380,
    margin=dict(l=0, r=0, t=50, b=60),
    yaxis=dict(range=[0, 110], title="Percent"),
    xaxis=dict(tickangle=-30),
    legend=dict(orientation="h", y=1.1, x=0),
)
st.plotly_chart(fig_cmp, use_container_width=True)

st.markdown(
    f"""
    <div class="card">
        <p style="color:{TEXT_MUTED}; font-size:0.85rem; line-height:1.6; margin:0;">
            Look for Anchoring Concepts where confidence sits well above correctness. This may signal
            times when an alternate conception feels convincing but is not the most scientifically
            accurate response.
        </p>
    </div>
    """,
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
