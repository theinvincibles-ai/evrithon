"""views/ripple_page.py - Screen for Module B: the Ripple Simulator."""

import pandas as pd
import streamlit as st

from engines.ripple_simulator import (EXTRA_ACTIONS, PRIMARY_ACTIONS, RippleSettings, build_network,
                                      compare_paths, simulate)
from engines.ripple_simulator import __doc__ as RULES_TEXT
from visualizations.network_view import draw_comparison, draw_network


def show():
    st.title("🌊 Ripple Simulator")
    st.caption("⚙️ Deterministic simulation - no AI decides anything here. This is a **hypothetical educational "
               "simulation** of a made-up class, not a prediction about real people.")
    st.write("A hurtful, unverified message about a classmate (the **Target**) lands in your class group chat. "
             "The **Sender** posts it and it reaches **You**. What will you do?")

    with st.expander("⚙️ Change the pretend class (settings)", expanded=False):
        c1, c2, c3 = st.columns(3)
        class_size = c1.slider("Classmates in the chat", 8, 50, 20)
        friends_each = c1.slider("Friends each person chats with", 2, 8, 4, step=2)
        share_chance = c2.slider("How tempting is it to forward? (share chance)", 0.0, 1.0, 0.5, 0.05)
        mutation_chance = c2.slider("Chance the story changes when forwarded", 0.0, 1.0, 0.2, 0.05)
        sender_contacts = c3.slider("Other people the Sender sends it to", 0, 6, 2)
        report_delay = c3.slider("Steps for the moderator to remove a report", 1, 5, 2)
        seed = c3.number_input("Seed (same seed = same class)", 0, 9999, 7)
    settings = RippleSettings(class_size, friends_each, share_chance, mutation_chance, sender_contacts,
                              report_delay, 8, int(seed))

    col1, col2 = st.columns([1, 1])
    action = col1.radio("Your main choice", list(PRIMARY_ACTIONS), format_func=PRIMARY_ACTIONS.get)
    extras = col2.multiselect("You can also...", list(EXTRA_ACTIONS), format_func=EXTRA_ACTIONS.get)

    result = simulate(settings, action, extras)
    graph = build_network(settings)
    metrics = result.metrics

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("People who saw it", f"{metrics['people_who_saw_it']} / {metrics['people_in_network']}")
    m2.metric("Saw a changed version", metrics["saw_changed_version"])
    m3.metric("Steps it kept spreading", metrics["spread_steps"])
    m4.metric("Unresolved risk (0-100)", metrics["unresolved_risk"])

    last_step = max(1, metrics["spread_steps"])
    step = st.slider("Watch it spread - step", 1, max(2, last_step), last_step) if last_step > 1 else 1
    st.plotly_chart(draw_network(graph, result, step, seed=settings.seed), use_container_width=True)
    st.caption("Grey = hasn't seen it · Yellow = saw it and stopped it · Light red = forwarded it · "
               "Dark-red ring = saw a changed version · Red lines = the message's path. Hover over a dot for details.")

    left, right = st.columns(2)
    with left:
        st.markdown("**Timeline**")
        for event_step, text in result.events:
            st.markdown(f"- **Step {event_step}:** {text}")
    with right:
        st.markdown("**What happened to the Target?**")
        st.markdown(f"- Saw the message: **{'yes' if metrics['target_saw_it'] else 'no'}**")
        st.markdown(f"- Got support from someone: **{'yes' if metrics['target_supported'] else 'no'}**")
        st.markdown(f"- Message removed by moderator: **{'step ' + str(metrics['removed_on_step']) if metrics['removed_on_step'] else 'no'}**")
        st.markdown(f"- Trusted adult involved: **{'yes' if metrics['trusted_adult_involved'] else 'no'}**")

    st.subheader("Compare choices")
    st.write("Same class, same settings, same extra actions - only your main choice changes.")
    rows = compare_paths(settings, extras)
    st.plotly_chart(draw_comparison(rows), use_container_width=True)
    table = pd.DataFrame(rows)[["Your choice", "people_who_saw_it", "saw_changed_version", "spread_steps",
                                "target_saw_it", "unresolved_risk"]]
    table.columns = ["Your choice", "Saw it", "Saw changed version", "Steps", "Target saw it", "Unresolved risk"]
    st.dataframe(table, hide_index=True, use_container_width=True)

    with st.expander("💡 How this works (the exact rules)"):
        st.markdown(RULES_TEXT.split("THE RULES (in plain words)")[1].replace("\n ", "\n"))
        st.markdown("""
**Unresolved risk score** (a simple teaching score, 0-100):
50 × (share of people who saw it) + 20 × (share of the whole network that saw a changed version)
+ 15 if the Target saw it and nobody supported them + 15 if nobody reported it or told an adult.

Every person gets one fixed "temptation number" from the seed, so when you compare choices,
it's the *same people* making decisions - only your action changes.
""")
