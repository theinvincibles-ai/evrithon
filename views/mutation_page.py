"""views/mutation_page.py - Screen for Module C: Rumour Mutation Tracker."""

import plotly.graph_objects as go
import streamlit as st

from engines.mutation_tracker import explain, track
from views.common import bullet_list, demo_data, how_it_works, provider, show_outcome_top


def load_sample():
    sample = next(s for s in demo_data()["mutation"] if s["name"] == st.session_state["mut_sample"])
    st.session_state["mut_count"] = len(sample["versions"])
    for i, text in enumerate(sample["versions"]):
        st.session_state[f"mut_v{i}"] = text
    st.session_state.pop("mut_result", None)


def show():
    st.title("🧬 Rumour Mutation Tracker")
    st.write("How does a story change as it's passed on? Enter the **original** and each **later version**.")
    st.warning("⚠️ Comparing versions is **not fact-checking**. A story changing doesn't prove it true or false.")

    col1, col2 = st.columns([3, 1])
    col1.selectbox("Try a made-up example", [s["name"] for s in demo_data()["mutation"]], key="mut_sample")
    col2.write("")
    col2.button("Load example", on_click=load_sample, use_container_width=True)

    count = st.number_input("How many versions?", min_value=3, max_value=8, key="mut_count", value=3)
    versions = []
    for i in range(int(count)):
        label = "Original (version 1)" if i == 0 else f"Version {i + 1}"
        versions.append(st.text_area(label, key=f"mut_v{i}", height=70))

    if st.button("Track the changes", type="primary"):
        try:
            tracking = track(versions)
            with st.spinner("Comparing..."):
                st.session_state["mut_result"] = (tracking, explain(tracking, provider()))
        except ValueError as problem:
            st.session_state.pop("mut_result", None)
            st.error(str(problem))

    saved = st.session_state.get("mut_result")
    if saved:
        tracking, outcome = saved
        show_tracking(tracking)
        st.subheader("Explanation")
        if not outcome.ok:
            st.error(outcome.message)
        else:
            show_outcome_top(outcome)
            st.write(outcome.result.overall_change)
            bullet_list(outcome.result.step_explanations)
            st.markdown("**Questions to ask before you believe or share it:**")
            bullet_list(outcome.result.questions_to_ask)

    how_it_works("""
- **Code (always the same answer):** each version is split into words and compared with the one before it,
  using Python's `difflib`. Word lists then spot *certainty* words ("definitely", "confirmed"), *doubt* words
  ("maybe", "I heard"), *exaggeration* ("everyone", "!!"), *minimising* ("just a joke"), source changes
  ("my cousin said"), number changes, flipped "not"s and pressure to share ("forward now!").
- **AI (Gemini):** writes a plain-language explanation of how the meaning changed - it is given the code's
  findings and told never to judge whether the claim is true.
- **Certainty line chart:** certainty words minus doubt words for each version.
""")


def show_tracking(tracking):
    versions = tracking["versions"]
    st.subheader("Timeline")
    figure = go.Figure(go.Scatter(x=[f"V{i + 1}" for i in range(len(versions))], y=tracking["certainty_path"],
                                  mode="lines+markers", line=dict(color="#e8590c", width=3)))
    figure.update_layout(height=250, margin=dict(l=10, r=10, t=30, b=10),
                         title="How certain does it sound? (certainty words − doubt words)")
    st.plotly_chart(figure, use_container_width=True)

    for i, step in enumerate(tracking["steps"]):
        with st.container(border=True):
            st.markdown(f"**Version {i + 1} → Version {i + 2}** · {step['word_similarity']}% of words kept")
            left, right = st.columns(2)
            left.caption("Before")
            left.write(versions[i])
            right.caption("After (green = added, red = removed)")
            right.markdown(step["highlight_html"], unsafe_allow_html=True)
            if step["changes"]:
                for name, detail in step["changes"]:
                    st.markdown(f"- **{name}:** {detail}")
            else:
                st.caption("No major change patterns found.")

    overall = tracking["overall"]
    st.markdown(f"**First vs. last version:** {overall['word_similarity']}% of words kept. "
                + (", ".join(name for name, _ in overall["changes"]) or "No major change patterns."))
