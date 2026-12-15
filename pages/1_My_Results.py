"""
Page 1 — My Results
Per-item response distributions organized by ACS Anchoring Concept, with click-to-expand
item detail (question text, selected and correct conceptions, vocabulary notes, tailored resources).

Questions are flagged (▲) when you were overconfident: average confidence is
high while the percent correct is low. Vocabulary notes and tailored resources are
shown for any question where an incorrect response was selected.

When the user arrives via a "View flagged items in {AC}" button on the
Predicted vs. Actual page, st.session_state["preselect_ac"] is set; this page
consumes it once to filter the AC multiselect down to that concept.
"""

import streamlit as st
import sys
import os
from pathlib import Path
import html

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import auth
from data import ANCHORING_CONCEPTS, ITEMS, RESOURCES, CORRECT_ANSWERS, get_data
from theme import (
    inject_css, page_header, data_banner, sidebar_about,
    CC_COLOR, AC_FADED_COLOR, FLAG_COLOR, TEXT_MUTED, TEXT,
)
from data import ANCHORING_CONCEPTS, ITEMS, RESOURCES, CORRECT_ANSWERS, ANSWER_CHOICES, get_data

# A question is flagged as overconfident when average confidence is ABOVE
# CONF_MID (Likert 1..5) and percent correct is BELOW PCT_MID (0..100).
CONF_MID = 3.0
PCT_MID = 50.0

st.set_page_config(page_title="My Results", page_icon=None, layout="wide")
auth.require_login()
inject_css()

page_header(
    "My Results",
        f'Response distributions for every question, with expandable details and tailored resources. Vocabulary notes and tailored learning resources are available in the full detail dropdown for any question where you selected an incorrect response. Questions where you were <span style="color:{FLAG_COLOR};">overconfident</span> are flagged (<span style="color:{FLAG_COLOR};">▲</span>), meaning that your reported confidence was high yet you selected an incorrect response.',
)

df, is_real = get_data()
data_banner(df, is_real)

# Overconfidence flag per question. Missing confidence or correctness data
# compares as False, so those questions are simply not flagged.
df = df.copy()
df["overconfident"] = (df["conf_mean"] > CONF_MID) & (df["cc_pct"] < PCT_MID)

# ── Summary stats ─────────────────────────────────────────────────────────────
flagged_df = df[df["overconfident"]]
total_items = len(df)
flagged_count = len(flagged_df)
resource_count = sum(len(v) for v in RESOURCES.values())

c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(
        f'<div class="stat"><div class="num">{total_items}</div>'
        f'<div class="label">Total Questions</div></div>',
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f'<div class="stat"><div class="num flag">{flagged_count}</div>'
        f'<div class="label">Questions Where You Were Overconfident</div></div>',
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        f'<div class="stat"><div class="num cc">{resource_count}</div>'
        f'<div class="label">Tailored Resources Available</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)

# ── Cross-page preselect ─────────────────────────────────────────────────────
_preselect_ac = st.session_state.pop("preselect_ac", None)
if _preselect_ac and _preselect_ac in ANCHORING_CONCEPTS:
    st.session_state["ac_filter_widget"] = [_preselect_ac]

# ── Controls ──────────────────────────────────────────────────────────────────
SORT_OPTIONS = [
    ("Question Number",               "item_number"),
    ("Overconfident Questions First", "flagged_first"),
]
SORT_LABELS = [label for label, _ in SORT_OPTIONS]
SORT_LABEL_TO_KEY = {label: key for label, key in SORT_OPTIONS}

# Preset groups of Anchoring Concepts. Names must match the Anchoring Concept
# names EXACTLY. None means "all concepts".
AC_PRESETS = {
    "All Anchoring Concepts": None,
    "Assessment Time Point 1": ["AC1: Atoms", "AC2: Bonding", "AC3: Structure & Function", "AC5: Reactions"],
    "Assessment Time Point 2": ["AC4: Intermolecular Forces"],
    "Assessment Time Point 3": ["AC6: Energy and Thermodynamics", "AC7: Kinetics"],
    "Assessment Time Point 4": ["AC8: Equilibrium"],
}

ALL_ACS = list(ANCHORING_CONCEPTS.keys())

if "ac_filter_widget" not in st.session_state:
    st.session_state["ac_filter_widget"] = ALL_ACS


def _apply_preset():
    """Runs when the Quick view dropdown changes; fills in the multiselect."""
    names = AC_PRESETS[st.session_state["ac_preset"]]
    if names is None:
        st.session_state["ac_filter_widget"] = ALL_ACS
    else:
        st.session_state["ac_filter_widget"] = [n for n in names if n in ANCHORING_CONCEPTS]


col_ctrl1, col_ctrl2, col_ctrl3, col_ctrl4 = st.columns([2, 2, 2, 2])
with col_ctrl1:
    sort_label = st.selectbox(
        "Sort questions within each Anchoring Concept by",
        SORT_LABELS,
    )
    sort_key = SORT_LABEL_TO_KEY[sort_label]
with col_ctrl2:
    show_flagged_only = st.checkbox("Show Overconfident Questions Only", value=False)
with col_ctrl3:
    st.selectbox(
        "Quick view: preset Anchoring Concepts",
        list(AC_PRESETS.keys()),
        key="ac_preset",
        on_change=_apply_preset,
    )
with col_ctrl4:
    selected_acs = st.multiselect(
        "Filter by Anchoring Concept",
        ALL_ACS,
        key="ac_filter_widget",
    )

# ── Legend ────────────────────────────────────────────────────────────────────
st.markdown(
    f"""
    <div class="legend-row">
        <span><span class="legend-dot" style="background:{CC_COLOR};"></span> Most Correct Conception</span>
        <span><span class="legend-dot" style="background:{AC_FADED_COLOR};"></span> Alternate Conception</span>
        <span style="color:{FLAG_COLOR}; font-weight:600;">▲ You were overconfident</span>
    </div>
    """,
    unsafe_allow_html=True,
)


# ── Helpers ───────────────────────────────────────────────────────────────────
def _got_wrong(iid: int, row) -> bool:
    """True when an incorrect response was selected for this question."""
    correct = CORRECT_ANSWERS[iid]
    return any(n > 0 for c, n in row["choice_counts"].items() if c != correct)


def _pill_style(choice: int, correct: int):
    """Return (pill_class, role_tag) for a given answer choice."""
    if choice == correct:
        return "pill cc", "Most Correct Conception"
    return "pill ac", "Alternate Conception"


def _choice_text(choice: int, correct: int, item: dict) -> str:
    """Return the conception text for a given answer choice (1..4).

    The alternate_conceptions list is stored in choice-number order
    (skipping the correct choice), so for correct=3 the wrong choices
    are [1, 2, 4] and map to alternate_conceptions[0], [1], [2].
    """
    if choice == correct:
        return item["correct_conception"]
    wrong_choices = [c for c in range(1, 5) if c != correct]
    try:
        ac_idx = wrong_choices.index(choice)
        return item["alternate_conceptions"][ac_idx]
    except (ValueError, IndexError):
        return ""


def render_resource_card(res: dict) -> str:
    """Return the HTML for one tailored-resource card."""
    return (
        f'<div class="resource-card">'
        f'<div class="resource-title">'
        f'<span class="resource-type">{res["type"]}</span>'
        f'<a href="{res["url"]}" target="_blank">{res["title"]}</a>'
        f'</div>'
        f'<p style="font-size:0.85rem; color:{TEXT_MUTED}; margin:0.4rem 0 0 0;">'
        f'{res["description"]}</p>'
        f'<div class="note asset" style="margin-top:0.5rem;">'
        f'<span class="label">Asset framing</span>{res["asset_note"]}</div>'
        f'</div>'
    )


def _response_blocks_html(iid: int, row, item: dict,
                          text_color: str, font_size: str, indent: str) -> str:
    """Build the pills for one question: every response students selected
    (in A..D order), then the correct conception if it wasn't among them."""
    counts = row["choice_counts"]
    correct = CORRECT_ANSWERS[iid]
    n_choices = 1 + len(item["alternate_conceptions"])

    selected = [c for c in range(1, n_choices + 1) if counts.get(c, 0) > 0]
    ordered = selected if correct in selected else selected + [correct]

    blocks = []
    for choice in ordered:
        letter = chr(ord("A") + choice - 1)
        text = _choice_text(choice, correct, item)
        pill_class, role_tag = _pill_style(choice, correct)
        selected_tag = " &middot; Selected" if choice in selected else ""

        blocks.append(
            f'<div style="margin-bottom:0.6rem;">'
            f'<span class="{pill_class}">{letter} &middot; '
            f'<span style="font-weight:600;">{role_tag}</span>{selected_tag}</span>'
            f'<p style="color:{text_color}; font-size:{font_size}; line-height:1.5; '
            f'margin:0.3rem 0 0 {indent};">{text}</p>'
            f'</div>'
        )
    return "".join(blocks)


def render_inline_summary(iid: int, row, item: dict) -> None:
    """Compact summary shown under each question label."""
    st.markdown(
        _response_blocks_html(iid, row, item, TEXT_MUTED, "0.82rem", "0"),
        unsafe_allow_html=True,
    )

FIGURE_DIR = Path(__file__).resolve().parent.parent / "figures"


def render_item_figures(iid: int) -> None:
    """Show any figure files saved for this question (item_12.png, item_12_a.png, ...)."""
    paths = sorted(FIGURE_DIR.glob(f"item_{iid}.*")) + sorted(FIGURE_DIR.glob(f"item_{iid}_*.*"))
    for path in paths:
        if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif"):
            st.image(str(path), width=500)

def _answer_text(iid: int, choice: int, correct: int, item: dict) -> str:
    """Text of the answer option a student saw (A..D)."""
    text = ANSWER_CHOICES.get(iid, {}).get(choice)
    if text is None and choice == correct:
        text = item.get("correct_choice")
    return html.escape(text) if text else "<em>(answer choice text not added yet)</em>"


def render_answer_choices(iid: int, row, item: dict) -> None:
    """Show the choice(s) the student selected, plus the correct choice."""
    counts = row["choice_counts"]
    correct = CORRECT_ANSWERS[iid]
    n_choices = 1 + len(item["alternate_conceptions"])

    selected = [c for c in range(1, n_choices + 1) if counts.get(c, 0) > 0]
    to_show = sorted(set(selected) | {correct})

    blocks = []
    for choice in to_show:
        letter = chr(ord("A") + choice - 1)
        was_selected = choice in selected
        if choice == correct and was_selected:
            tag = "Selected &middot; Correct"
        elif choice == correct:
            tag = "Correct answer"
        else:
            tag = "Selected"
        blocks.append(
            f'<div style="margin-bottom:0.5rem;">'
            f'<span style="font-size:0.78rem; font-weight:600; color:{TEXT_MUTED};">'
            f'{letter} &middot; {tag}</span>'
            f'<p style="color:{TEXT}; font-size:0.92rem; line-height:1.5; margin:0.15rem 0 0 0;">'
            f'{_answer_text(iid, choice, correct, item)}</p>'
            f'</div>'
        )
    st.markdown("".join(blocks), unsafe_allow_html=True)

def render_full_detail(iid: int, row, item: dict, got_wrong: bool) -> None:
    """Full item detail: question text, the selected response(s) plus the
    correct one if needed, and (when an incorrect response was selected)
    the vocabulary note and tailored resources."""
    st.markdown(
        f'<p style="font-size:1rem; font-weight:500; color:{TEXT}; '
        f'margin:0 0 0.9rem 0; line-height:1.5;">{item["text"]}</p>',
        unsafe_allow_html=True,
    )
    render_item_figures(iid)
    render_answer_choices(iid, row, item)
    
    st.markdown(
        _response_blocks_html(iid, row, item, TEXT, "0.88rem", "0.5rem"),
        unsafe_allow_html=True,
    )

    if not got_wrong:
        return

    if item.get("vocab_note"):
        st.markdown(
            f'<div class="note"><span class="label">Vocabulary</span>'
            f'{item["vocab_note"]}</div>',
            unsafe_allow_html=True,
        )

    if iid in RESOURCES:
        st.markdown(
            f'<p style="color:{TEXT_MUTED}; font-size:0.82rem; line-height:1.5; '
            f'margin:0.9rem 0 0.4rem 0;">'
            "Tailored pedagogical resources for this question. "
            "These are framed positioning alternate conceptions as "
            "productive starting points rather than errors to correct."
            "</p>",
            unsafe_allow_html=True,
        )
        resources_html = "".join(render_resource_card(res) for res in RESOURCES[iid])
        st.markdown(resources_html, unsafe_allow_html=True)
    else:
        st.markdown(
            f'<p style="color:{TEXT_MUTED}; font-size:0.82rem; margin-top:0.9rem;">'
            "Resources for this question are being developed. "
            "The resource library grows as CER literature and tools expand.</p>",
            unsafe_allow_html=True,
        )


# ── Per-AC blocks ─────────────────────────────────────────────────────────────
for ac_name, ac_info in ANCHORING_CONCEPTS.items():
    if ac_name not in selected_acs:
        continue

    ac_items = [i for i in ac_info["items"] if i in ITEMS]
    ac_df = df[df["item_id"].isin(ac_items)].copy()

    if show_flagged_only:
        ac_df = ac_df[ac_df["overconfident"]]
        if ac_df.empty:
            continue

    if sort_key == "flagged_first":
        ac_df = ac_df.sort_values(["overconfident", "item_id"], ascending=[False, True])
    else:
        ac_df = ac_df.sort_values("item_id")

    n_flagged_in_ac = int(ac_df["overconfident"].sum())
    flag_html = (
        f'<span class="flag-badge">{n_flagged_in_ac} overconfident</span>'
        if n_flagged_in_ac > 0 else ""
    )

    st.markdown(
        f'<div class="card" style="margin-bottom:0.5rem;">'
        f'<div style="display:flex; align-items:center; gap:0.5rem;">'
        f'<h3 style="margin:0;">{ac_name}</h3>{flag_html}</div>'
        f'<p style="color:{TEXT_MUTED}; font-size:0.82rem; margin: 0.25rem 0 0;">'
        f'{ac_info["description"]}</p></div>',
        unsafe_allow_html=True,
    )

    for _, row in ac_df.iterrows():
        iid = int(row["item_id"])
        item = ITEMS[iid]
        is_flagged = bool(row["overconfident"])
        got_wrong = _got_wrong(iid, row)

        flag_suffix = "  ▲" if is_flagged else ""
        st.markdown(
            f'<p style="font-size:0.95rem; font-weight:600; margin:0.8rem 0 0.3rem 0; '
            f'color:{FLAG_COLOR if is_flagged else TEXT};">Question {iid}{flag_suffix}</p>',
            unsafe_allow_html=True,
        )
        render_inline_summary(iid, row, item)

        expander_label = (
            f"Full detail and resources for Question {iid}"
            if got_wrong
            else f"Full detail for Question {iid}"
        )
        with st.expander(expander_label):
            render_full_detail(iid, row, item, got_wrong)

sidebar_about()