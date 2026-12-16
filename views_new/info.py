"""
views_new/info.py - The "Learn more" pages: About, How to use, Safety and Trust, Help and Support.

Plain text only. No AI, no saving, no forms. Everything written here is true of the app as built
(see docs/KNOWN_LIMITATIONS.md for the honest limits).
"""

import streamlit as st

from views import theme


def _page_head(tag, title, lead):
    st.markdown(f"<div class='evn-head'><div class='evn-tag'>{tag}</div></div>", unsafe_allow_html=True)
    st.title(title)
    st.write(lead)


def about():
    _page_head("About", "About Evrithon", "Evrithon helps students see what a message can do, before it spreads, and choose a kinder response.")
    st.markdown(theme.badge("AI reads and explains") + " " + theme.badge("Rules do the numbers", "rules") + " "
                + theme.badge("Nothing is saved", "warm"), unsafe_allow_html=True)
    st.subheader("The problem")
    st.write("A hurtful message or an unchecked rumour can reach a whole class in minutes, and it often gets bigger each time it is "
             "passed on. The person who sends it, and the people who forward it, rarely see what happens next.")
    st.subheader("What Evrithon does")
    st.write("You open a made-up class chat, or bring your own. Evrithon then walks you through six stages: **Understand** the chat, "
             "**Trace** how far it could spread, watch the story **Evolve**, **Question** the AI itself, **Repair** with a kinder reply, "
             "and finish with a **Report**. You can also type your own message in the chat and the whole case follows it.")
    left, right = st.columns(2, gap="large")
    with left, st.container(border=True):
        st.subheader("Vision")
        st.write("A digital world where every student can pause, understand the impact of a message, and choose kindness.")
    with right, st.container(border=True):
        st.subheader("Mission")
        st.write("Use AI carefully to help students notice bullying, rumours and distress, practise kind and honest replies, "
                 "and know when to ask a trusted adult for help.")
    st.subheader("Who it is for")
    st.write("Students in Grades 6 to 8 first. Teachers and school counsellors can use it to start a class conversation about "
             "digital citizenship.")
    st.subheader("Built for")
    st.write("Evrithon is an entry for the SparkX National AI Challenge 2026-27, Junior category, theme J2 KindSpace: "
             "Digital Safety and Emotional Wellbeing. It is a learning tool, not a crisis service.")
    st.caption("Built with Python, Streamlit and Google Gemini. NetworkX and Plotly draw the spread picture.")


def how_to():
    _page_head("Guide", "How to use Evrithon", "Six stages, one story. It takes about five minutes.")
    steps = [("1 · Understand", "Read the chat on the phone. Chips on the messages show what the AI found, such as possibly hurtful or rumour. "
                                "Use **View as** to see it through someone else's eyes. Type your own message to see how it might land."),
             ("2 · Trace", "Choose what you would do with the message: forward, don't forward, or verify first. Add actions like telling a "
                           "trusted adult. Move the step slider to watch it spread."),
             ("3 · Evolve", "See how the story changes each time it is retold. Green is added, red is removed."),
             ("4 · Question", "Ask the AI to tell the story from each side. Does it treat both people fairly? This is an experiment, not proof."),
             ("5 · Repair", "See a kinder way to say the same thing, then practise a real choice in a short story."),
             ("6 · Report", "Get a one-page summary of the case and a better plan.")]
    for title, text in steps:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(text)
    st.subheader("Good to know")
    st.write("- Use **made-up names**. Do not type real names, phone numbers, addresses, passwords or school IDs.\n"
             "- The **Toolbox** has each tool on its own if you want to try just one.\n"
             "- Turn on **Use offline mode** in the sidebar to see how it works without AI. It is clearly labelled and simpler.\n"
             "- **Clear session** wipes everything you typed.")


def safety():
    _page_head("Trust", "Safety and Trust", "What Evrithon does to keep you safe, and where it can be wrong.")
    st.subheader("Your privacy")
    st.write("- Evrithon **does not save or log** what you type. There are no accounts and no database.\n"
             "- Before any text is analysed, phone numbers, emails, links, social handles, passwords, simple addresses and ID numbers are **hidden**.\n"
             "- When a chat goes to the AI, each sender's name becomes **Person A, Person B**... Gemini never sees the senders' names; "
             "Evrithon puts the names back in the answer you see.\n"
             "- In live mode, the text you type is sent to **Google's Gemini** service to be analysed. Simulations and comparisons run "
             "inside Evrithon and are not sent anywhere.\n"
             "- Please still use made-up names: a name that is only mentioned (never a sender) is not hidden.")
    st.subheader("Which parts are AI, which are plain code")
    st.table({"Part": ["Reading the chat and the coach", "Pretend classmates", "Explanations and the case summary", "Spread simulation and risk score",
                       "Safety checks and danger words"],
              "Who does it": ["AI (Gemini)", "AI, always labelled \"AI-simulated\"", "AI", "Fixed rules, no AI", "Fixed rules, always on, even offline"]})
    st.subheader("Safeguards")
    st.write("- **Prompt-injection defence:** text that tries to give the AI new orders is treated as plain text.\n"
             "- **Output filter:** everything the AI writes is checked before it is shown.\n"
             "- **Danger words:** signs of self-harm, threats or pressure always trigger a calm \"talk to a trusted adult\" message.\n"
             "- **Fair wording:** it describes behaviour, not people. It never calls anyone a bully from one message.\n"
             "- **Honest labels:** every result says whether it came from AI or from simple offline rules, and why.")
    st.subheader("Where it can be wrong")
    st.write("- AI answers can be wrong or change between runs.\n"
             "- Offline rules only match word patterns, so they miss sarcasm and slang.\n"
             "- The spread simulation is a **teaching model** with invented rules. It is not a prediction about real people.\n"
             "- Pretend classmates are made up. They are not real people and not a prediction of how anyone would reply.\n"
             "- Reading screenshots and Hinglish works best with live AI.")
    st.info("Evrithon is a learning tool, not a crisis service. It cannot contact anyone for you.")


def support():
    _page_head("Help", "Help and Support", "If you or someone you know needs help, start here.")
    st.error("**If someone is in danger right now, call 112 (India) or tell a trusted adult immediately.**")
    st.subheader("Who to talk to")
    st.write("A parent or guardian, a teacher, or your school counsellor. You do not have to handle this alone, and it is never "
             "the targeted person's job to fix it.")
    st.table({"Helpline (India)": ["Emergency", "CHILDLINE (children in need of help)", "Tele-MANAS (free mental health support)",
                                   "National cyber crime helpline"],
              "Number": ["112", "1098", "14416", "1930"]})
    st.caption("Check with your school for local help as well. Evrithon cannot call these for you.")
    st.subheader("If you are being bullied online")
    st.write("1. Do not reply or take revenge.\n2. Save the messages (take a screenshot).\n3. Block or mute the person.\n"
             "4. Tell a trusted adult.\n5. Report it to the app or platform where it happened.")
    st.subheader("If you see it happening to someone else")
    st.write("Don't forward it. Check on the person privately. Ask for a source if it is a rumour. Tell an adult. "
             "These are exactly the choices you can practise in the Case Studio.")
    st.subheader("Questions and answers")
    with st.expander("Is my chat saved?"):
        st.write("No. Nothing you type is saved by Evrithon. **Clear session** wipes the screen too.")
    with st.expander("Why does it say \"AI not used here\"?"):
        st.write("The AI was busy, slow or turned off, so Evrithon used simple offline rules and says so. Try again in a moment, "
                 "or press **Test AI connection** in the sidebar.")
    with st.expander("Is the pretend classmate real?"):
        st.write("No. Pretend classmates are made up by AI, labelled \"AI-simulated\", and only use names already in the chat.")
    with st.expander("Can I use my real chat?"):
        st.write("Please do not. Use made-up names and leave out private details. Evrithon hides phone numbers, emails, links and the senders' names "
                 "before anything goes to the AI, but a name that is only mentioned in a message is not hidden.")
    with st.expander("How do I report a problem?"):
        st.write("Tell your teacher or the person who shared Evrithon with you, and say which page and what you typed (made-up names only).")
