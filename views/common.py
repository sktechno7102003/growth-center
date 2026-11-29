"""Shared UI helpers: cached data, the global as-of date, formatting and the colour system."""
from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import db, metrics as M

# Vibrant, consistent palette. Same campaign = same colour on every chart.
CAMPAIGN_COLORS = {
    "Paid Social": "#F43F5E",
    "Creator Partners": "#F59E0B",
    "Campus Ambassadors": "#8B5CF6",
    "College Partnerships": "#10B981",
    "Student Referrals": "#0EA5E9",
    "Community Groups": "#EC4899",
    "Organic Search": "#14B8A6",
}
FLAG_COLORS = {"Scale": "#10B981", "Keep": "#3B82F6", "Change": "#F59E0B", "Stop / cut": "#EF4444",
               "Watch": "#94A3B8", "No data": "#CBD5E1"}
PRIMARY = "#4F46E5"
ACCENT = "#EC4899"
GOOD, WARN, BAD = "#10B981", "#F59E0B", "#EF4444"


@st.cache_resource(show_spinner="Loading data...")
def _load(version: int) -> M.Data:
    return M.load_data()


def data() -> M.Data:
    return _load(db.data_version())


def as_of() -> date:
    D = data()
    if "as_of" not in st.session_state:
        st.session_state["as_of"] = D.history_end
    return st.session_state["as_of"]


def sidebar_controls() -> None:
    D = data()
    with st.sidebar:
        st.markdown("### 🗓️ Snapshot date")
        as_of()  # make sure the key exists before the widget is drawn

        def _set(d):
            st.session_state["as_of"] = d

        st.date_input("Show data as of (end of day IST)", key="as_of",
                      min_value=D.history_start, max_value=D.history_end,
                      help="Every page and the AI copilot use this date. Nothing after it is counted, "
                           "so you can replay the campaign as it looked on any day.")
        quick = st.columns(3)
        quick[0].button("1 Mar", width="stretch", on_click=_set, args=(date(2025, 3, 1),))
        quick[1].button("1 Apr", width="stretch", on_click=_set, args=(date(2025, 4, 1),))
        quick[2].button("Final", width="stretch", on_click=_set, args=(D.history_end,))
        a = as_of()
        phase = "🎉 After event" if a >= D.event_end else ("🎪 Event days" if a >= D.event_start else
                                                          f"📣 Pre-event · {(D.event_start - a).days} days to go")
        st.caption(f"{D.event['event_name']} · {D.event_start:%d %b}–{D.event_end:%d %b %Y} · {phase}")


def inr(x, dec=0) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "–"
    return f"₹{x:,.{dec}f}"


def pct(x, dec=0) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "–"
    return f"{x * 100:.{dec}f}%"


def num(x) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "–"
    return f"{x:,.0f}"


def style_fig(fig: go.Figure, height: int = 360, legend: bool = True) -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10), template="plotly_white",
                      font=dict(family="Inter, system-ui, sans-serif", size=13),
                      legend=dict(orientation="h", yanchor="top", y=-0.2, x=0) if legend else None,
                      showlegend=legend, title_font=dict(size=16))
    return fig


def kpi_card(col, label: str, value: str, sub: str, color: str, progress: float | None = None) -> None:
    bar = ""
    if progress is not None:
        w = max(0, min(progress, 1.2)) / 1.2 * 100
        bar = (f"<div style='background:#EEF2FF;border-radius:6px;height:8px;margin-top:8px'>"
               f"<div style='width:{w:.0f}%;background:{color};height:8px;border-radius:6px'></div></div>")
    col.markdown(
        f"<div style='border-radius:14px;padding:14px 16px;background:linear-gradient(135deg,{color}14,{color}05);"
        f"border:1px solid {color}40'>"
        f"<div style='font-size:13px;color:#475569;font-weight:600'>{label}</div>"
        f"<div style='font-size:28px;font-weight:800;color:#0F172A;line-height:1.2'>{value}</div>"
        f"<div style='font-size:12.5px;color:#475569'>{sub}</div>{bar}</div>",
        unsafe_allow_html=True)


def flag_badge(flag: str) -> str:
    c = FLAG_COLORS.get(flag, "#94A3B8")
    return f"<span style='background:{c};color:white;padding:2px 10px;border-radius:999px;font-size:12px;font-weight:700'>{flag}</span>"


def page_header(title: str, subtitle: str) -> None:
    st.markdown(f"<h2 style='margin-bottom:0'>{title}</h2><div style='color:#64748B;margin-bottom:12px'>{subtitle}</div>",
                unsafe_allow_html=True)


def ask_copilot(prompt: str, key: str, label: str = "🤖 Ask copilot") -> None:
    """Button that sends a prepared question to the copilot page."""
    if st.button(label, key=key):
        st.session_state["copilot_prefill"] = prompt
        st.switch_page("views/copilot.py")


def chart(fig: go.Figure, key: str | None = None) -> None:
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False}, key=key)
