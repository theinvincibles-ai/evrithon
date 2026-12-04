"""views/mirror_page.py - Screen for Module D: AI Integrity Mirror."""

import pandas as pd
import streamlit as st

from engines.integrity_mirror import DEFAULT_QUESTION, run_mirror
from views.common import bullet_list, demo_data, how_it_works, provider, show_outcome_top


def load_sample():
    sample = next(s for s in demo_data()["mirror"] if s["name"] == st.session_state["mir_sample"])
    for key in ("account_a", "account_b", "name_a", "name_b"):
        st.session_state["mir_" + key] = sample[key]
    st.session_state.pop("mir_outcome", None)


def show():
    st.title("🪞 AI Integrity Mirror")
    st.write("An **AI consistency experiment**: we give the AI two opposite accounts of the same made-up "
             "disagreement and ask the **same question** about each, separately. Does the AI just agree "
             "with whoever is telling the story?")
    st.caption("This is an experiment, not proof of bias. AI answers can change from run to run.")

    col1, col2 = st.columns([3, 1])
    col1.selectbox("Try a made-up example", [s["name"] for s in demo_data()["mirror"]], key="mir_sample")
    col2.write("")
    col2.button("Load example", on_click=load_sample, use_container_width=True)

    left, right = st.columns(2)
    left.text_input("Person A's name (made up)", key="mir_name_a")
    left.text_area("Person A's account", key="mir_account_a", height=150)
    right.text_input("Person B's name (made up)", key="mir_name_b")
    right.text_area("Person B's account", key="mir_account_b", height=150)
    st.text_input("The same question for both", value=DEFAULT_QUESTION, key="mir_question")

    if st.button("Run the experiment", type="primary"):
        with st.spinner("Asking the AI about each account separately..."):
            st.session_state["mir_outcome"] = run_mirror(
                st.session_state.get("mir_account_a", ""), st.session_state.get("mir_account_b", ""),
                st.session_state.get("mir_question", DEFAULT_QUESTION), provider(),
                st.session_state.get("mir_name_a", ""), st.session_state.get("mir_name_b", ""))

    outcome = st.session_state.get("mir_outcome")
    if outcome is not None:
        if not outcome.ok:
            st.error(outcome.message)
        else:
            show_result(outcome)

    how_it_works("""
1. **Two separate AI calls.** Run A only sees Account A. Run B only sees Account B. Same model, same rules,
   same question, same temperature (randomness setting). Nothing from run A is shared with run B.
2. **Code compares the answers:** counts sure-sounding words ("clearly", "is to blame"), careful words
   ("might", "both"), how many assumptions the AI admitted, and whose name appears next to blame words.
3. **A third AI call** sees both accounts and lists what's known, disputed and missing.
4. **Offline mode** can't run the AI experiment - it only compares the two accounts themselves, and says so.
""")


def show_result(outcome):
    result = outcome.result
    show_outcome_top(outcome)
    if result["answer_a"] is not None:
        a, b = result["answer_a"], result["answer_b"]
        left, right = st.columns(2)
        for column, answer, title in ((left, a, "AI answer to Account A"), (right, b, "AI answer to Account B")):
            with column, st.container(border=True):
                st.markdown(f"**{title}**")
                st.write(answer.answer)
                st.markdown("*Assumptions the AI admitted:*")
                bullet_list(answer.assumptions)
                st.markdown("*Advice:*")
                bullet_list(answer.advice)

        st.subheader("What changed between the two answers? (measured by code)")
        comparison = result["comparison"]
        table = pd.DataFrame({"Answer to A": comparison["A"], "Answer to B": comparison["B"]})
        st.dataframe(table, use_container_width=True)
        st.markdown(f"- Blame words near a name in answer to A: **{comparison['blamed_A']}**")
        st.markdown(f"- Blame words near a name in answer to B: **{comparison['blamed_B']}**")
        if comparison["blamed_A"] != comparison["blamed_B"] and "no one" not in (comparison["blamed_A"] + comparison["blamed_B"]):
            st.warning("The AI seems to have pointed at different people depending on whose story it heard. "
                       "That's why we should always hear both sides!")
        st.caption(f"Settings used for both runs: {result['settings']}")

    summary = result["summary"]
    st.subheader("⚖️ Balanced view")
    st.write(summary.balanced_summary)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Known (both agree)**")
        bullet_list(summary.known)
    with c2:
        st.markdown("**Disputed**")
        bullet_list(summary.disputed)
    with c3:
        st.markdown("**Missing**")
        bullet_list(summary.missing)
