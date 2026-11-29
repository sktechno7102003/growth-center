"""CampusFest Growth Center: entry point. Run with:  streamlit run app.py"""
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")
st.set_page_config(page_title="CampusFest Growth Center", page_icon="🎪", layout="wide")

# On Streamlit Community Cloud the key lives in st.secrets; expose it the same way as .env does locally.
import os  # noqa: E402
try:
    for _k in ("GROQ_API_KEY", "GROQ_MODEL", "DATABASE_URL"):
        if _k in st.secrets and not os.getenv(_k):
            os.environ[_k] = str(st.secrets[_k])
except Exception:  # no secrets file locally
    pass

from core import db  # noqa: E402
from views import common  # noqa: E402

db.ensure_initialised()

pages = {
    "Measure & diagnose": [
        st.Page("views/overview.py", title="Command Center", icon="🎯", default=True),
        st.Page("views/campaigns.py", title="Campaigns", icon="📣"),
        st.Page("views/diagnostics.py", title="Diagnostics", icon="🔍"),
    ],
    "Decide & act": [
        st.Page("views/planner.py", title="Budget Planner", icon="🧮"),
        st.Page("views/tasks.py", title="Tasks & Decisions", icon="✅"),
        st.Page("views/copilot.py", title="AI Copilot", icon="🤖"),
    ],
    "Data": [
        st.Page("views/data.py", title="Data & Quality", icon="🗂️"),
    ],
}
nav = st.navigation(pages)
with st.sidebar:
    st.markdown("<div style='font-size:20px;font-weight:800;color:#4F46E5'>🎪 CampusFest Growth Center</div>"
                "<div style='color:#64748B;font-size:13px;margin-bottom:8px'>Attendee growth command center</div>",
                unsafe_allow_html=True)
common.sidebar_controls()
nav.run()
