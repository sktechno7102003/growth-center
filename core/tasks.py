"""Execution layer: campaign plan, tasks and decision log (all persistent in the DB).

Both the UI and the AI copilot call these functions, so an action created from chat is
exactly the same record as one created by hand.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

from . import db, metrics as M

TASK_STATUSES = ["To do", "In progress", "Done", "Dropped"]
PRIORITIES = ["High", "Medium", "Low"]
CAMPAIGN_STATUSES = ["Active", "Paused", "Stopped"]
DECISIONS = ["Scale", "Keep", "Change", "Stop", "Shift budget", "Test"]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ------------------------------------------------------------------ tasks
def list_tasks() -> pd.DataFrame:
    t = db.read_table("tasks")
    if t.empty:
        return t
    t["task_id"] = t["task_id"].astype(int)
    return t.sort_values("task_id")


def create_task(title: str, owner_name: str, due_date: str, campaign_id: str | None = None,
                priority: str = "Medium", kpi: str | None = None, baseline_as_of: str | None = None,
                source: str = "manual", notes: str = "") -> int:
    if not title or not title.strip():
        raise ValueError("Task title is required.")
    if priority not in PRIORITIES:
        priority = "Medium"
    if kpi and kpi not in M.KPI_LABELS:
        raise ValueError(f"Unknown KPI '{kpi}'. Use one of {list(M.KPI_LABELS)}.")
    t = list_tasks()
    new_id = int(t["task_id"].max()) + 1 if len(t) else 1
    row = {"task_id": new_id, "title": title.strip(), "campaign_id": campaign_id or None,
           "owner_name": owner_name or "Unassigned", "due_date": str(due_date), "status": "To do",
           "priority": priority, "kpi": kpi or None, "baseline_as_of": baseline_as_of,
           "source": source, "created_at": _now(), "completed_at": None, "notes": notes or ""}
    db.write_table(pd.concat([t, pd.DataFrame([row])], ignore_index=True), "tasks")
    db.bump_version()
    return new_id


def update_task(task_id: int, **fields) -> None:
    t = list_tasks()
    if task_id not in set(t["task_id"]):
        raise ValueError(f"Task {task_id} not found.")
    if "status" in fields and fields["status"] not in TASK_STATUSES:
        raise ValueError(f"Status must be one of {TASK_STATUSES}.")
    idx = t.index[t["task_id"] == task_id][0]
    for k, v in fields.items():
        if k in t.columns:
            t.loc[idx, k] = v
    if fields.get("status") == "Done" and pd.isna(t.loc[idx, "completed_at"]):
        t.loc[idx, "completed_at"] = _now()
    db.write_table(t, "tasks")
    db.bump_version()


def save_tasks(df: pd.DataFrame) -> None:
    """Save an edited task table from the UI (keeps completed_at in sync with status)."""
    df = df.copy()
    for i, r in df.iterrows():
        if r.get("status") == "Done" and (pd.isna(r.get("completed_at")) or not r.get("completed_at")):
            df.loc[i, "completed_at"] = _now()
    db.write_table(df, "tasks")
    db.bump_version()


def task_impact(D: M.Data, as_of: date) -> pd.DataFrame:
    """Action -> result. Compares the KPI over the 14 days BEFORE the task's baseline date with the
    KPI over the period FROM the baseline date to the selected date. Counts are per day, costs are
    period costs, so a cumulative total that always grows cannot fake an improvement."""
    t = list_tasks()
    if t.empty:
        return t
    rows = []
    for _, r in t.iterrows():
        if not r.get("kpi") or pd.isna(r.get("kpi")):
            continue
        b_date = pd.to_datetime(r["baseline_as_of"] or r["created_at"]).date()
        camp = r["campaign_id"] if isinstance(r["campaign_id"], str) and r["campaign_id"] else None
        pre_start = max(D.history_start, b_date - timedelta(days=14))
        before = M.kpi_window(D, pre_start, b_date, r["kpi"], camp)
        after = M.kpi_window(D, b_date, as_of, r["kpi"], camp) if as_of > b_date else None
        change = (after - before) if (before is not None and after is not None) else None
        lower_is_better = r["kpi"].startswith("cost") or r["kpi"] == "spend"
        verdict = None
        if change is not None and before:
            pct = change / before
            good = pct < -0.05 if lower_is_better else pct > 0.05
            bad = pct > 0.05 if lower_is_better else pct < -0.05
            verdict = "Improved" if good else ("Worse" if bad else "No clear change")
        unit = "per day" if r["kpi"] in ("registrations", "confirmed", "visitors", "spend") else (
            "INR" if r["kpi"].startswith("cost") else "rate")
        rows.append({"task_id": r["task_id"], "title": r["title"], "status": r["status"],
                     "campaign": D.campaign_names.get(camp, "All campaigns"), "kpi": r["kpi"], "unit": unit,
                     "baseline_as_of": str(b_date), "before": before, "now": after, "change": change,
                     "verdict": verdict or ("Pick a date after the baseline" if after is None else "n/a (no data yet)")})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ decision log
def list_decisions() -> pd.DataFrame:
    d = db.read_table("decision_log")
    return d.sort_values("logged_at", ascending=False) if len(d) else d


def log_decision(decision: str, evidence: str, as_of: str, campaign_id: str | None = None,
                 made_by: str = "Growth team", task_id: int | None = None) -> int:
    if decision not in DECISIONS:
        raise ValueError(f"Decision must be one of {DECISIONS}.")
    d = db.read_table("decision_log")
    new_id = int(pd.to_numeric(d["decision_id"]).max()) + 1 if len(d) else 1
    row = {"decision_id": new_id, "logged_at": _now(), "as_of": as_of, "campaign_id": campaign_id,
           "decision": decision, "evidence": evidence, "made_by": made_by, "task_id": task_id}
    db.write_table(pd.concat([d, pd.DataFrame([row])], ignore_index=True), "decision_log")
    db.bump_version()
    return new_id


# ------------------------------------------------------------------ campaign plan
def campaign_plan() -> pd.DataFrame:
    p = db.read_table("campaign_plan")
    p["planned_budget_inr"] = pd.to_numeric(p["planned_budget_inr"], errors="coerce").fillna(0).astype(int)
    return p


def save_campaign_plan(new: pd.DataFrame, as_of: str, made_by: str = "Growth team") -> list[str]:
    """Save edits; every status or budget change is written to the decision log automatically."""
    old = campaign_plan().set_index("campaign_id")
    changes = []
    for _, r in new.iterrows():
        o = old.loc[r["campaign_id"]]
        if r["status"] != o["status"]:
            dec = {"Paused": "Stop", "Stopped": "Stop", "Active": "Scale"}.get(r["status"], "Change")
            msg = f"{r['campaign_name']}: status {o['status']} -> {r['status']}"
            log_decision(dec, msg, as_of, r["campaign_id"], made_by)
            changes.append(msg)
        if int(r["planned_budget_inr"]) != int(o["planned_budget_inr"]):
            msg = f"{r['campaign_name']}: planned budget INR {int(o['planned_budget_inr']):,} -> INR {int(r['planned_budget_inr']):,}"
            log_decision("Shift budget", msg, as_of, r["campaign_id"], made_by)
            changes.append(msg)
    db.write_table(new, "campaign_plan")
    db.bump_version()
    return changes


def apply_budget_plan(alloc: dict, as_of: str, note: str) -> None:
    p = campaign_plan()
    p["planned_budget_inr"] = p["campaign_id"].map(lambda c: int(round(alloc.get(c, 0))))
    db.write_table(p, "campaign_plan")
    log_decision("Shift budget", note, as_of, None, "Planner")
