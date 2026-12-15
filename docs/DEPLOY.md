# Put Evrithon online with Streamlit Community Cloud (free)

You do this once. Takes about 10 minutes. **Never paste your Gemini key into chat or into any file in the repo.**

1. Go to **https://share.streamlit.io** and sign in with GitHub (the `theinvincibles-ai` account).
2. Click **Create app → "Deploy a public app from GitHub"** (private repos work too after you allow access).
3. Pick the repository **theinvincibles-ai/evrithon**, branch **main**, main file **app.py**.
4. Open **Advanced settings → Python version 3.12 or 3.13**, then in the **Secrets** box paste exactly (with your real key):
   ```toml
   GEMINI_API_KEY = "paste-your-key-here"
   ```
5. Click **Deploy**. Wait for the build (2-4 minutes). You get a link like `https://evrithon.streamlit.app`.
6. Open the link. The sidebar should say **🤖 Live AI: Google Gemini**. If it says "Offline mode - no Gemini key found", the secret wasn't saved: App → ⋮ → Settings → Secrets.
7. Open **Context Intelligence → Load example → Analyse**. The result box should say **AI-generated analysis - Google Gemini**. If it says "Offline rules" with a reason, read the reason (wrong key, rate limit, model name).

**If the model name is rejected:** add a line to Secrets, e.g. `GEMINI_MODEL = "gemini-3.5-flash-lite"` (any model name listed in Google AI Studio).

**Before the demo:** open the link 5 minutes early (free apps go to sleep and need a wake-up click). Keep a second tab with offline mode switched on as a backup.

**Rotating the key:** if the key ever appears somewhere public, delete it in Google AI Studio and create a new one.
