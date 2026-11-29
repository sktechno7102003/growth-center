from datetime import timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import metrics as M, tasks as T
from views.common import GOOD, BAD, PRIMARY, as_of, chart, data, page_header, style_fig

D, a = data(), as_of()
page_header("✅ Tasks & Decisions", "Owners, deadlines and status for every action, the KPI each action should move, "
            "and whether it moved (action → result). Edits are saved to the database.")

names = D.campaign_names
owners = sorted(set(D.campaigns["owner_name"]) | {"Growth lead"})

# ---------------------------------------------------------------- create
with st.expander("➕ New task", expanded=False):
    with st.form("new_task", clear_on_submit=True):
        c = st.columns([2.5, 1, 1])
        title = c[0].text_input("Task")
        owner = c[1].selectbox("Owner", owners)
        due = c[2].date_input("Due", value=a + timedelta(days=7))
        c2 = st.columns([1.2, 1, 1.4])
        camp = c2[0].selectbox("Campaign", [None] + list(names), format_func=lambda x: "All / none" if x is None else names[x])
        prio = c2[1].selectbox("Priority", T.PRIORITIES, index=1)
        kpi = c2[2].selectbox("KPI it should move", [None] + list(M.KPI_LABELS), format_func=lambda x: "None" if x is None else M.KPI_LABELS[x])
        if st.form_submit_button("Create task", type="primary"):
            try:
                tid = T.create_task(title, owner, str(due), camp, prio, kpi, str(a), "manual")
                st.success(f"Task #{tid} created. Baseline for its KPI = value on {a}.")
            except ValueError as e:
                st.error(str(e))

# ---------------------------------------------------------------- board
tasks = T.list_tasks()
cols = st.columns(len(T.TASK_STATUSES[:3]))
colors = {"To do": "#F59E0B", "In progress": "#4F46E5", "Done": "#10B981"}
for col, status in zip(cols, T.TASK_STATUSES[:3]):
    sub = tasks[tasks["status"] == status]
    col.markdown(f"<div style='background:{colors[status]};color:white;border-radius:10px;padding:6px 12px;font-weight:700'>"
                 f"{status} · {len(sub)}</div>", unsafe_allow_html=True)
    for _, r in sub.iterrows():
        overdue = status != "Done" and pd.notna(r["due_date"]) and pd.to_datetime(r["due_date"]).date() < a
        col.markdown(
            f"<div style='border:1px solid #E2E8F0;border-left:5px solid {colors[status]};border-radius:10px;padding:8px 10px;margin:6px 0'>"
            f"<b>#{r['task_id']} {r['title']}</b><br><span style='font-size:12.5px;color:#475569'>"
            f"👤 {r['owner_name']} · 📅 {r['due_date']}{' · <b style=color:#EF4444>overdue</b>' if overdue else ''} · {r['priority']}"
            f"{' · 📣 ' + names.get(r['campaign_id'], '') if isinstance(r['campaign_id'], str) and r['campaign_id'] else ''}"
            f"{' · 🤖 copilot' if r['source'] == 'copilot' else ''}</span></div>", unsafe_allow_html=True)

st.markdown("#### Edit tasks")
edited = st.data_editor(
    tasks, hide_index=True, key="task_editor", num_rows="dynamic",
    column_order=["task_id", "title", "owner_name", "due_date", "status", "priority", "campaign_id", "kpi", "baseline_as_of", "source", "notes"],
    disabled=["task_id", "source", "baseline_as_of"],
    column_config={
        "task_id": "#", "title": st.column_config.TextColumn("Task", width="large"),
        "owner_name": st.column_config.SelectboxColumn("Owner", options=owners),
        "status": st.column_config.SelectboxColumn("Status", options=T.TASK_STATUSES, required=True),
        "priority": st.column_config.SelectboxColumn("Priority", options=T.PRIORITIES),
        "campaign_id": st.column_config.SelectboxColumn("Campaign", options=list(names)),
        "kpi": st.column_config.SelectboxColumn("KPI", options=list(M.KPI_LABELS)),
        "due_date": st.column_config.TextColumn("Due (YYYY-MM-DD)"),
    })
if st.button("💾 Save task changes", type="primary"):
    if edited["task_id"].isna().any():
        start = int(pd.to_numeric(edited["task_id"]).max() or 0)
        for i in edited.index[edited["task_id"].isna()]:
            start += 1
            edited.loc[i, ["task_id", "source", "created_at", "baseline_as_of"]] = [start, "manual", pd.Timestamp.now().isoformat(timespec="seconds"), str(a)]
            if pd.isna(edited.loc[i, "status"]):
                edited.loc[i, "status"] = "To do"
    T.save_tasks(edited)
    st.success("Saved.")
    st.rerun()

# ---------------------------------------------------------------- action -> result
st.markdown("### 📊 Action → result")
st.caption(f"Each task's KPI over the 14 days before its baseline date vs from the baseline to the selected date ({a}). "
           "Counts are per day and costs are period costs, so growing totals cannot fake an improvement. Move the snapshot date to watch results land.")
imp = T.task_impact(D, a)
if imp.empty:
    st.info("No tasks with a KPI yet.")
else:
    st.dataframe(imp, hide_index=True, column_config={
        "task_id": "#", "title": st.column_config.TextColumn("Task", width="large"),
        "before": st.column_config.NumberColumn("Before (14d pre-baseline)", format="%.2f"),
        "now": st.column_config.NumberColumn("After (baseline → date)", format="%.2f"), "unit": "Unit",
        "change": st.column_config.NumberColumn("Change", format="%+.2f")})
    good = imp[imp["verdict"].isin(["Improved", "Worse", "No clear change"])]
    if not good.empty:
        pctchg = (good["change"] / good["before"]).fillna(0)
        fig = go.Figure(go.Bar(x=pctchg, y=[f"#{i} {t[:45]}" for i, t in zip(good["task_id"], good["title"])], orientation="h",
                               marker_color=[GOOD if v == "Improved" else (BAD if v == "Worse" else "#94A3B8") for v in good["verdict"]],
                               text=[f"{p:+.0%} {k}" for p, k in zip(pctchg, good["kpi"])], textposition="outside"))
        fig.update_layout(title="KPI change since each task's baseline (green = improved)", xaxis_tickformat=".0%")
        chart(style_fig(fig, 80 + 50 * len(good), legend=False))
    st.caption("This shows correlation in time, not proof of causation. Use a holdout (e.g. 10% without reminders) to prove impact.")

# ---------------------------------------------------------------- decisions
st.markdown("### 🧭 Decision log")
with st.form("decision", clear_on_submit=True):
    c = st.columns([1, 1.2, 3])
    dec = c[0].selectbox("Decision", T.DECISIONS)
    camp = c[1].selectbox("Campaign", [None] + list(names), format_func=lambda x: "All" if x is None else names[x], key="dec_camp")
    ev = c[2].text_input("Evidence (numbers that justify it)")
    if st.form_submit_button("Log decision"):
        if ev.strip():
            T.log_decision(dec, ev, str(a), camp)
            st.success("Logged.")
        else:
            st.error("Add the evidence.")
dl = T.list_decisions()
if len(dl):
    dl = dl.assign(campaign=dl["campaign_id"].map(names).fillna("All"))
    st.dataframe(dl[["logged_at", "as_of", "decision", "campaign", "evidence", "made_by"]], hide_index=True,
                 column_config={"evidence": st.column_config.TextColumn("Evidence", width="large")})
