import json
import os

import streamlit as st

from core import copilot as C
from views.common import as_of, data, page_header

D, a = data(), as_of()
page_header("🤖 AI Growth Analyst & Copilot",
            f"Answers from this app's live data as of <b>{a:%d %b %Y}</b> (change it in the sidebar). Every number comes from a tool call you can inspect; "
            "actions are proposed and only saved after you confirm.")

if "chat_ui" not in st.session_state:
    st.session_state.chat_ui = []      # [{"role", "text", "trace", "model"}]
    st.session_state.chat_hist = []    # message dicts incl. tool calls (kept for follow-ups)
    st.session_state.pending = []

key_ok = bool(os.getenv("GROQ_API_KEY") or st.session_state.get("user_key"))
with st.sidebar:
    st.markdown("### 🤖 Copilot")
    if not key_ok:
        st.text_input("Groq API key (kept only in this browser session)", type="password", key="user_key",
                      help="Free key: console.groq.com/keys. Or set GROQ_API_KEY in .env")
    if st.button("🧹 New conversation", width="stretch"):
        st.session_state.chat_ui, st.session_state.chat_hist, st.session_state.pending = [], [], []
        st.rerun()

SUGGESTIONS = [
    "Are we on track to hit the visitor goal? Why or why not?",
    "Which campaign should we cut and where should that money go?",
    "Compare Paid Social and Student Referrals on cost and show-up.",
    "If the budget is cut to ₹2,00,000 next year, what is the best plan?",
    "How many visitors were female?",
    "Create a task for the weakest campaign's owner to fix it.",
]
if not st.session_state.chat_ui:
    st.markdown("**Try one:**")
    cols = st.columns(3)
    for i, s in enumerate(SUGGESTIONS):
        if cols[i % 3].button(s, key=f"sug{i}", width="stretch"):
            st.session_state["copilot_prefill"] = s
            st.rerun()

for m in st.session_state.chat_ui:
    with st.chat_message(m["role"], avatar="🧑‍💼" if m["role"] == "user" else "🤖"):
        st.markdown(m["text"])
        if m.get("trace"):
            with st.expander(f"🔎 How this was calculated · {len(m['trace'])} tool call(s){' · ' + m['model'] if m.get('model') else ''}"):
                for i, t in enumerate(m["trace"], 1):
                    st.markdown(f"**{i}. `{t['tool']}`** `{json.dumps(t['args'], default=str)}`")
                    st.json(t["result"], expanded=False)

# ---------------------------------------------------------------- pending actions
if st.session_state.pending:
    st.markdown("#### ⏳ Proposed actions (need your confirmation)")
    for i, p in enumerate(list(st.session_state.pending)):
        with st.container(border=True):
            label = {"propose_task": "Create task", "propose_task_update": "Update task",
                     "propose_campaign_status": "Change campaign status", "propose_decision": "Log decision"}.get(p["type"], p["type"])
            st.markdown(f"**{label}**")
            st.json(p["args"], expanded=True)
            c = st.columns([1, 1, 6])
            if c[0].button("✅ Confirm", key=f"ok{i}", type="primary"):
                try:
                    msg = C.apply_proposal(p, a)
                    st.session_state.pending.remove(p)
                    st.session_state.chat_ui.append({"role": "assistant", "text": f"✅ {msg} (confirmed by you)"})
                    st.toast(msg, icon="✅")
                except Exception as e:  # noqa: BLE001
                    st.error(str(e))
                st.rerun()
            if c[1].button("✖️ Cancel", key=f"no{i}"):
                st.session_state.pending.remove(p)
                st.session_state.chat_ui.append({"role": "assistant", "text": f"Cancelled: {label}."})
                st.rerun()

# ---------------------------------------------------------------- input
prompt = st.chat_input("Ask about performance, bottlenecks, budgets or tasks…")
prompt = prompt or st.session_state.pop("copilot_prefill", None)
if prompt:
    st.session_state.chat_ui.append({"role": "user", "text": prompt})
    with st.chat_message("user", avatar="🧑‍💼"):
        st.markdown(prompt)
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("Analysing your data… (on the free AI tier a busy minute can take up to ~60 s)"):
            ctx = C.Ctx(D, a, pending=st.session_state.pending)
            out = C.chat(st.session_state.chat_hist, prompt, ctx, api_key=st.session_state.get("user_key") or None)
    st.session_state.chat_ui.append({"role": "assistant", "text": out["text"], "trace": out["trace"], "model": out["model"]})
    st.rerun()
