"""Metric engine: the single source of truth.

Every number on the dashboard, in the planner and in the AI copilot comes from the
functions in this file. They follow the source pack rules:

- A selected date means the END of that day in Asia/Kolkata. Nothing after it leaks in.
- Exact repeated IDs are import copies and count once.
- For status histories, the latest version at or before the cutoff wins.
- Attendance = distinct EXTERNAL people with an admitted + verified check-in.
- Spend = net posted ledger (credits are negative), deduplicated by activity_id.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np
import pandas as pd

from . import db

# Thresholds used for Scale / Keep / Change / Stop flags. Shown in the UI and README.
THRESHOLDS = {
    "scale_cost_ratio": 0.8,     # cost per outcome <= 80% of blended -> candidate to scale
    "stop_cost_ratio": 1.5,      # cost per outcome >= 150% of blended -> stop / cut
    "change_cost_ratio": 1.2,    # between 120% and 150% -> change the approach
    "min_show_up_to_scale": 0.75,
    "low_show_up": 0.60,         # post-event: show-up below 60% -> change (volume without attendance)
    "fatigue_increase": 0.30,    # pre-event: cost per registration up 30%+ vs previous 14 days
    "min_confirm_rate": 0.80,    # pre-event: confirmed / registered below 80% -> change
}

KPI_LABELS = {
    "registrations": "Registrations (distinct people)",
    "confirmed": "Confirmed registrations",
    "visitors": "Verified unique visitors",
    "spend": "Marketing spend (INR)",
    "cost_per_registration": "Cost per registration (INR)",
    "cost_per_confirmed": "Cost per confirmed registration (INR)",
    "cost_per_visitor": "Cost per verified visitor (INR)",
    "show_up_rate": "Show-up rate (visitors / registered)",
    "confirm_rate": "Confirm rate (confirmed / registered)",
}

DATE_COLS = {
    "src_event": ["history_start", "history_end", "event_starts_at", "event_ends_at"],
    "src_targets": ["effective_at"],
    "src_campaigns": ["created_at", "planned_start_at", "planned_end_at"],
    "src_daily": ["activity_date"],
    "src_people": ["first_seen_at"],
    "src_interactions": ["occurred_at"],
    "src_registrations": ["registered_at"],
    "src_reg_history": ["effective_at"],
    "src_checkins": ["occurred_at"],
}


def _to_ist(s: pd.Series) -> pd.Series:
    """Parse to naive IST timestamps. Values with an offset are converted to IST."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return s.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None) if s.dt.tz is not None else s
    s2 = s.astype("string")
    has_tz = s2.str.contains(r"(?:[+-]\d{2}:?\d{2}|Z)$", regex=True, na=False)
    out = pd.to_datetime(s2.where(~has_tz), errors="coerce", format="mixed")
    if has_tz.any():
        aware = pd.to_datetime(s2.where(has_tz), errors="coerce", utc=True, format="mixed")
        out = out.where(~has_tz, aware.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None))
    return out


@dataclass
class Data:
    event: dict
    targets: pd.DataFrame
    campaigns: pd.DataFrame
    daily: pd.DataFrame
    people: pd.DataFrame
    interactions: pd.DataFrame
    registrations: pd.DataFrame
    history: pd.DataFrame
    checkins: pd.DataFrame
    quality: dict = field(default_factory=dict)

    @property
    def campaign_names(self) -> dict:
        return dict(zip(self.campaigns["campaign_id"], self.campaigns["campaign_name"]))

    @property
    def event_start(self) -> date:
        return pd.Timestamp(self.event["event_starts_at"]).date()

    @property
    def event_end(self) -> date:
        return pd.Timestamp(self.event["event_ends_at"]).date()

    @property
    def history_start(self) -> date:
        return pd.Timestamp(self.event["history_start"]).date()

    @property
    def history_end(self) -> date:
        return pd.Timestamp(self.event["history_end"]).date()


def load_data() -> Data:
    """Read source tables from the DB, parse dates, deduplicate, and record data quality."""
    raw = {t: db.read_table(t) for t in db.SHEETS.values()}
    for t, cols in DATE_COLS.items():
        for c in cols:
            if c in raw[t].columns:
                raw[t][c] = _to_ist(raw[t][c])

    q = {}

    def dedupe(df, key, label):
        before = len(df)
        out = df[df[key].isna() | ~df.duplicated(subset=[key])].copy()  # rows added without an ID are kept
        q[label] = {"raw_rows": before, "duplicates_removed": before - len(out), "kept": len(out)}
        return out

    daily = dedupe(raw["src_daily"], "activity_id", "Daily Marketing")
    people = dedupe(raw["src_people"], "person_id", "People")
    inter = dedupe(raw["src_interactions"], "interaction_id", "Interest and Engagement")
    regs = dedupe(raw["src_registrations"], "registration_id", "Registrations")
    hist = dedupe(raw["src_reg_history"], "history_id", "Registration History")
    ck = dedupe(raw["src_checkins"], "event_id", "Check-ins")

    for df in (daily, inter, regs, hist, ck):
        for col in ("campaign_id",):
            if col in df.columns:
                df[col] = df[col].replace({"": None})
    daily["marketing_spend_inr"] = pd.to_numeric(daily["marketing_spend_inr"], errors="coerce").fillna(0)

    ext = set(people.loc[people["person_type"] == "external", "person_id"])
    q["Excluded people"] = people["person_type"].value_counts().to_dict()
    q["Check-in results"] = ck["result"].value_counts().to_dict()
    q["Check-in verification"] = ck["verification"].value_counts().to_dict()
    q["Vendor credit rows (negative spend)"] = int((daily["marketing_spend_inr"] < 0).sum())
    q["External people"] = len(ext)

    people["is_external"] = people["person_type"].eq("external")
    for df in (inter, regs, hist, ck):
        df["is_external"] = df["person_id"].isin(ext)

    event = raw["src_event"].iloc[0].to_dict()
    return Data(event=event, targets=raw["src_targets"].sort_values("effective_at"),
                campaigns=raw["src_campaigns"], daily=daily, people=people, interactions=inter,
                registrations=regs, history=hist, checkins=ck, quality=q)


# --------------------------------------------------------------------------- snapshot
def cutoff(as_of: date) -> pd.Timestamp:
    return pd.Timestamp(as_of) + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)


@dataclass
class Snap:
    as_of: date
    people: pd.DataFrame        # external identified people, first seen <= cutoff
    regs: pd.DataFrame          # external registrations created <= cutoff
    status: pd.DataFrame        # latest status per external registration <= cutoff
    visits: pd.DataFrame        # one row per verified external visitor (first admission)
    daily: pd.DataFrame         # marketing rows <= as_of
    interactions: pd.DataFrame  # external identified interactions <= cutoff
    target: dict
    event_started: bool
    event_over: bool


def snap(D: Data, as_of: date) -> Snap:
    cut = cutoff(as_of)
    people = D.people[D.people["is_external"] & (D.people["first_seen_at"] <= cut)]
    regs = D.registrations[D.registrations["is_external"] & (D.registrations["registered_at"] <= cut)]
    h = D.history[D.history["is_external"] & (D.history["effective_at"] <= cut)]
    status = h.sort_values(["effective_at", "history_id"]).groupby("registration_id").tail(1)
    ck = D.checkins[D.checkins["is_external"] & (D.checkins["occurred_at"] <= cut)
                    & D.checkins["result"].eq("admitted") & D.checkins["verification"].eq("verified")]
    visits = ck.sort_values("occurred_at").groupby("person_id").head(1)
    daily = D.daily[D.daily["activity_date"] <= cut]
    inter = D.interactions[D.interactions["is_external"] & (D.interactions["occurred_at"] <= cut)]
    tv = D.targets[D.targets["effective_at"] <= cut]
    target = (tv.iloc[-1] if len(tv) else D.targets.iloc[0]).to_dict()
    return Snap(as_of=as_of, people=people, regs=regs, status=status, visits=visits, daily=daily,
                interactions=inter, target=target,
                event_started=as_of >= D.event_start, event_over=as_of >= D.event_end)


def _safe_div(a, b):
    try:
        return float(a) / float(b) if b else None
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------- headline
def headline(D: Data, as_of: date) -> dict:
    s = snap(D, as_of)
    registered = s.regs["person_id"].nunique()
    confirmed = s.status.loc[s.status["status"] == "confirmed", "person_id"].nunique()
    visitors = s.visits["person_id"].nunique()
    reg_visitors = s.visits.loc[s.visits["registration_id"].notna(), "person_id"].nunique()
    walk_ins = visitors - reg_visitors
    spend = float(s.daily["marketing_spend_inr"].sum())
    t = s.target
    planned_show_up = _safe_div(t["unique_external_visitors_goal"], t["registration_goal"])
    return {
        "as_of": str(as_of),
        "target_version": t["target_version"],
        "identified_people": int(s.people["person_id"].nunique()),
        "identified_goal": int(t["identified_external_people_goal"]),
        "registered": int(registered),
        "registration_goal": int(t["registration_goal"]),
        "confirmed": int(confirmed),
        "cancelled": int(s.status.loc[s.status["status"] == "cancelled", "person_id"].nunique()),
        "waitlisted": int(s.status.loc[s.status["status"] == "waitlisted", "person_id"].nunique()),
        "visitors": int(visitors),
        "visitor_goal": int(t["unique_external_visitors_goal"]),
        "registered_visitors": int(reg_visitors),
        "walk_ins": int(walk_ins),
        "spend_inr": round(spend),
        "budget_inr": int(t["marketing_budget_inr"]),
        "show_up_rate": _safe_div(reg_visitors, registered) if s.event_started else None,
        "planned_show_up_rate": planned_show_up,
        "cost_per_registration": _safe_div(spend, registered),
        "cost_per_visitor": _safe_div(spend, reg_visitors) if s.event_started else None,
        "event_started": s.event_started,
        "event_over": s.event_over,
        "reach_reported_sum": int(s.daily["reported_reach"].sum()),
        "clicks": int(s.daily["clicks"].sum()),
        "landing_sessions": int(s.daily["landing_page_sessions"].sum()),
    }


def funnel(D: Data, as_of: date, campaign_id: str | None = None) -> pd.DataFrame:
    """Stage counts. Anonymous platform stages are labelled so they are not read as people."""
    s = snap(D, as_of)
    f = (lambda df, col="campaign_id": df if campaign_id is None else df[df[col] == campaign_id])
    daily, people, regs, status, visits = (f(s.daily), f(s.people, "first_campaign_id"), f(s.regs),
                                           f(s.status), f(s.visits))
    rows = [
        ("Reported reach (anonymous, not unique)", int(daily["reported_reach"].sum()), "anonymous"),
        ("Clicks (anonymous events)", int(daily["clicks"].sum()), "anonymous"),
        ("Identified people", people["person_id"].nunique(), "people"),
        ("Registered", regs["person_id"].nunique(), "people"),
        ("Confirmed", status.loc[status["status"] == "confirmed", "person_id"].nunique(), "people"),
        ("Verified visitors", visits["person_id"].nunique(), "people"),
    ]
    out = pd.DataFrame(rows, columns=["stage", "count", "kind"])
    return out


# --------------------------------------------------------------------------- campaigns
def campaign_table(D: Data, as_of: date) -> pd.DataFrame:
    s = snap(D, as_of)
    camps = D.campaigns[["campaign_id", "campaign_name", "channel", "owner_name"]].copy()
    g = lambda df, col, how="nunique", key="campaign_id": df.groupby(key)[col].agg(how)

    camps["spend_inr"] = camps["campaign_id"].map(g(s.daily, "marketing_spend_inr", "sum")).fillna(0)
    camps["impressions"] = camps["campaign_id"].map(g(s.daily, "impressions", "sum")).fillna(0)
    camps["clicks"] = camps["campaign_id"].map(g(s.daily, "clicks", "sum")).fillna(0)
    camps["landing_sessions"] = camps["campaign_id"].map(g(s.daily, "landing_page_sessions", "sum")).fillna(0)
    camps["identified"] = camps["campaign_id"].map(g(s.people, "person_id", key="first_campaign_id")).fillna(0)
    camps["registered"] = camps["campaign_id"].map(g(s.regs, "person_id")).fillna(0)
    conf = s.status[s.status["status"] == "confirmed"]
    camps["confirmed"] = camps["campaign_id"].map(g(conf, "person_id")).fillna(0)
    camps["cancelled"] = camps["campaign_id"].map(g(s.status[s.status["status"] == "cancelled"], "person_id")).fillna(0)
    camps["visitors"] = camps["campaign_id"].map(g(s.visits, "person_id")).fillna(0)

    camps["ctr"] = camps["clicks"] / camps["impressions"].replace(0, np.nan)
    camps["identified_to_registered"] = camps["registered"] / camps["identified"].replace(0, np.nan)
    camps["confirm_rate"] = camps["confirmed"] / camps["registered"].replace(0, np.nan)
    camps["cost_per_registration"] = camps["spend_inr"] / camps["registered"].replace(0, np.nan)
    camps["cost_per_confirmed"] = camps["spend_inr"] / camps["confirmed"].replace(0, np.nan)
    if s.event_started:
        camps["show_up_rate"] = camps["visitors"] / camps["registered"].replace(0, np.nan)
        camps["cost_per_visitor"] = camps["spend_inr"] / camps["visitors"].replace(0, np.nan)
    else:
        camps["show_up_rate"] = np.nan
        camps["cost_per_visitor"] = np.nan
    total_spend = camps["spend_inr"].sum()
    camps["spend_share"] = camps["spend_inr"] / total_spend if total_spend else np.nan
    outcome = "visitors" if s.event_started else "confirmed"
    tot_out = camps[outcome].sum()
    camps["outcome_share"] = camps[outcome] / tot_out if tot_out else np.nan

    # Recent trend: cost per registration last 14 days vs the 14 days before
    cut = pd.Timestamp(as_of)
    def window(a, b):
        sp = s.daily[(s.daily["activity_date"] > cut - pd.Timedelta(days=a)) & (s.daily["activity_date"] <= cut - pd.Timedelta(days=b))]
        rg = s.regs[(s.regs["registered_at"] > cutoff(as_of) - pd.Timedelta(days=a)) & (s.regs["registered_at"] <= cutoff(as_of) - pd.Timedelta(days=b))]
        return sp.groupby("campaign_id")["marketing_spend_inr"].sum(), rg.groupby("campaign_id")["person_id"].nunique()
    sp_now, rg_now = window(14, 0)
    sp_prev, rg_prev = window(28, 14)
    camps["registrations_last_14d"] = camps["campaign_id"].map(rg_now).fillna(0)
    camps["cpr_last_14d"] = camps["campaign_id"].map(sp_now).fillna(0) / camps["registrations_last_14d"].replace(0, np.nan)
    prev_regs = camps["campaign_id"].map(rg_prev).fillna(0)
    camps["cpr_prev_14d"] = camps["campaign_id"].map(sp_prev).fillna(0) / prev_regs.replace(0, np.nan)

    flags = [_flag(r, camps, s.event_started) for _, r in camps.iterrows()]
    camps["flag"] = [f[0] for f in flags]
    camps["flag_reason"] = [f[1] for f in flags]
    for c in ["spend_inr", "impressions", "clicks", "landing_sessions", "identified", "registered",
              "confirmed", "cancelled", "visitors", "registrations_last_14d"]:
        camps[c] = camps[c].astype(int)
    return camps.sort_values("spend_inr", ascending=False).reset_index(drop=True)


def _flag(r, camps, event_started):
    T = THRESHOLDS
    if r["spend_inr"] <= 0 and r["registered"] == 0:
        return "No data", "No spend or registrations yet."
    if event_started:
        blended = camps["spend_inr"].sum() / max(camps["visitors"].sum(), 1)
        cost, label = r["cost_per_visitor"], "cost per visitor"
    else:
        blended = camps["spend_inr"].sum() / max(camps["confirmed"].sum(), 1)
        cost, label = r["cost_per_confirmed"], "cost per confirmed registration"
    if pd.isna(cost):
        return "Watch", f"No {label} yet."
    ratio = cost / blended if blended else np.nan
    base = f"{label} INR {cost:,.0f} vs blended INR {blended:,.0f} ({ratio:.0%})"
    if ratio >= T["stop_cost_ratio"]:
        return "Stop / cut", base + "; at or above 150% of blended."
    if event_started:
        su = r["show_up_rate"]
        if not pd.isna(su) and su < T["low_show_up"]:
            return "Change", base + f"; show-up only {su:.0%}, volume is not turning into attendance."
        if ratio <= T["scale_cost_ratio"] and (pd.isna(su) or su >= T["min_show_up_to_scale"]):
            return "Scale", base + f"; show-up {su:.0%}."
    else:
        now, prev = r["cpr_last_14d"], r["cpr_prev_14d"]
        if not pd.isna(now) and not pd.isna(prev) and prev > 0 and now / prev - 1 >= T["fatigue_increase"]:
            return "Change", base + f"; cost per registration up {now / prev - 1:.0%} vs previous 14 days (fatigue)."
        if not pd.isna(r["confirm_rate"]) and r["confirm_rate"] < T["min_confirm_rate"]:
            return "Change", base + f"; confirm rate {r['confirm_rate']:.0%} is low."
        if ratio <= T["scale_cost_ratio"]:
            return "Scale", base + "."
    if ratio >= T["change_cost_ratio"]:
        return "Change", base + "; between 120% and 150% of blended."
    return "Keep", base + "."


# --------------------------------------------------------------------------- KPI for tasks
def kpi_value(D: Data, as_of: date, kpi: str, campaign_id: str | None = None):
    if campaign_id:
        t = campaign_table(D, as_of)
        row = t[t["campaign_id"] == campaign_id]
        if row.empty:
            return None
        r = row.iloc[0]
        m = {"registrations": r["registered"], "confirmed": r["confirmed"], "visitors": r["visitors"],
             "spend": r["spend_inr"], "cost_per_registration": r["cost_per_registration"],
             "cost_per_confirmed": r["cost_per_confirmed"], "cost_per_visitor": r["cost_per_visitor"],
             "show_up_rate": r["show_up_rate"], "confirm_rate": r["confirm_rate"]}
    else:
        h = headline(D, as_of)
        m = {"registrations": h["registered"], "confirmed": h["confirmed"], "visitors": h["visitors"],
             "spend": h["spend_inr"], "cost_per_registration": h["cost_per_registration"],
             "cost_per_confirmed": _safe_div(h["spend_inr"], h["confirmed"]),
             "cost_per_visitor": h["cost_per_visitor"], "show_up_rate": h["show_up_rate"],
             "confirm_rate": _safe_div(h["confirmed"], h["registered"])}
    v = m.get(kpi)
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)


def kpi_window(D: Data, start: date, end: date, kpi: str, campaign_id: str | None = None):
    """KPI measured over a period (not cumulative), so before/after comparisons are fair.

    Counts are returned per day; costs are period spend / period outcomes; rates are the value at `end`.
    """
    days = max((end - start).days, 1)
    a = kpi_value(D, start, "spend", campaign_id) or 0.0, kpi_value(D, start, "registrations", campaign_id) or 0.0, \
        kpi_value(D, start, "confirmed", campaign_id) or 0.0, kpi_value(D, start, "visitors", campaign_id) or 0.0
    b = kpi_value(D, end, "spend", campaign_id) or 0.0, kpi_value(D, end, "registrations", campaign_id) or 0.0, \
        kpi_value(D, end, "confirmed", campaign_id) or 0.0, kpi_value(D, end, "visitors", campaign_id) or 0.0
    d_spend, d_regs, d_conf, d_vis = (b[i] - a[i] for i in range(4))
    if kpi == "registrations":
        return d_regs / days
    if kpi == "confirmed":
        return d_conf / days
    if kpi == "visitors":
        return d_vis / days
    if kpi == "spend":
        return d_spend / days
    if kpi == "cost_per_registration":
        return _safe_div(d_spend, d_regs)
    if kpi == "cost_per_confirmed":
        return _safe_div(d_spend, d_conf)
    return kpi_value(D, end, kpi, campaign_id)


# --------------------------------------------------------------------------- time series
def weekly(D: Data, as_of: date) -> pd.DataFrame:
    """Per campaign per week (Monday start): spend, registrations, cost per registration."""
    s = snap(D, as_of)
    d = s.daily.assign(week=s.daily["activity_date"].dt.to_period("W-SUN").dt.start_time)
    r = s.regs.assign(week=s.regs["registered_at"].dt.to_period("W-SUN").dt.start_time)
    sp = d.groupby(["week", "campaign_id"])["marketing_spend_inr"].sum().rename("spend_inr")
    rg = r.groupby(["week", "campaign_id"])["person_id"].nunique().rename("registrations")
    out = pd.concat([sp, rg], axis=1).fillna(0).reset_index()
    out["campaign_name"] = out["campaign_id"].map(D.campaign_names)
    out["cost_per_registration"] = out["spend_inr"] / out["registrations"].replace(0, np.nan)
    return out.sort_values(["campaign_id", "week"])


def cumulative_daily(D: Data, as_of: date) -> pd.DataFrame:
    """Daily cumulative registrations and spend for the pacing chart."""
    s = snap(D, as_of)
    days = pd.date_range(D.history_start, as_of, freq="D")
    regs = s.regs.groupby(s.regs["registered_at"].dt.normalize())["person_id"].nunique().reindex(days, fill_value=0).cumsum()
    spend = s.daily.groupby(s.daily["activity_date"].dt.normalize())["marketing_spend_inr"].sum().reindex(days, fill_value=0).cumsum()
    return pd.DataFrame({"date": days, "registrations": regs.values, "spend_inr": spend.values})


def projection(D: Data, as_of: date) -> dict:
    """Simple, explainable forecast of final registrations and visitors.

    Registrations: current + last-14-day daily run-rate x days left until the event opens.
    Visitors: projected registrations x planned show-up rate (visitor goal / registration goal,
    taken from the target plan, not from the outcome) + walk-ins seen so far.
    """
    h = headline(D, as_of)
    if h["event_started"]:
        return {"method": "actual", "projected_registrations": h["registered"],
                "projected_visitors": h["visitors"], "note": "Event has started; showing actuals."}
    s = snap(D, as_of)
    recent = s.regs[s.regs["registered_at"] > cutoff(as_of) - pd.Timedelta(days=14)]["person_id"].nunique()
    run_rate = recent / 14
    days_left = max((D.event_start - as_of).days, 0)
    proj_regs = h["registered"] + run_rate * days_left
    su = h["planned_show_up_rate"] or 0.0
    proj_vis = proj_regs * su
    return {"method": "run-rate", "run_rate_per_day": round(run_rate, 1), "days_left": days_left,
            "projected_registrations": round(proj_regs), "planned_show_up_rate": su,
            "projected_visitors": round(proj_vis),
            "note": "Assumption: last 14 days' registration pace continues; show-up = target plan ratio. Walk-ins not included."}


def gap_decomposition(D: Data, as_of: date) -> dict:
    """Why are we above/below the visitor goal? Splits the gap into volume, show-up and walk-ins.

    target_visitors = registration_goal x planned_rate
    gap = (registered - registration_goal) x planned_rate      <- registration volume
        + (registered_visitors - registered x planned_rate)     <- show-up rate
        + walk_ins                                              <- unregistered visitors
    Before the event, projected registrations/visitors are used and labelled as projections.
    """
    h = headline(D, as_of)
    rate = h["planned_show_up_rate"] or 0.0
    if h["event_started"]:
        regs, reg_vis, walk, basis = h["registered"], h["registered_visitors"], h["walk_ins"], "actual"
    else:
        p = projection(D, as_of)
        regs, reg_vis, walk, basis = p["projected_registrations"], p["projected_visitors"], 0, "projected"
    volume = (regs - h["registration_goal"]) * rate
    show = reg_vis - regs * rate
    total = reg_vis + walk
    return {"basis": basis, "visitor_goal": h["visitor_goal"], "planned_show_up_rate": rate,
            "registration_effect": round(volume), "show_up_effect": round(show), "walk_in_effect": int(walk),
            "visitors": int(round(total)), "gap": int(round(total - h["visitor_goal"]))}


def change_between(D: Data, start: date, end: date) -> pd.DataFrame:
    """What changed between two dates, by campaign (new registrations, spend, cost per registration)."""
    a, b = campaign_table(D, start), campaign_table(D, end)
    m = b.merge(a[["campaign_id", "registered", "spend_inr", "visitors"]], on="campaign_id", suffixes=("", "_start"))
    m["new_registrations"] = m["registered"] - m["registered_start"]
    m["new_spend_inr"] = m["spend_inr"] - m["spend_inr_start"]
    m["new_visitors"] = m["visitors"] - m["visitors_start"]
    m["period_cost_per_registration"] = m["new_spend_inr"] / m["new_registrations"].replace(0, np.nan)
    tot = m["new_registrations"].sum()
    m["share_of_new_registrations"] = m["new_registrations"] / tot if tot else np.nan
    return m[["campaign_id", "campaign_name", "new_spend_inr", "new_registrations", "new_visitors",
              "period_cost_per_registration", "share_of_new_registrations"]].sort_values("new_registrations", ascending=False)


def cohort_show_up(D: Data, as_of: date) -> pd.DataFrame:
    """Show-up rate by the week people registered (only meaningful once the event has started)."""
    s = snap(D, as_of)
    r = s.regs.drop_duplicates("person_id").assign(week=lambda x: x["registered_at"].dt.to_period("W-SUN").dt.start_time)
    visited = set(s.visits["person_id"])
    r["visited"] = r["person_id"].isin(visited)
    out = r.groupby("week").agg(registered=("person_id", "nunique"), visited=("visited", "sum")).reset_index()
    out["show_up_rate"] = out["visited"] / out["registered"]
    return out


def engagement(D: Data, as_of: date) -> pd.DataFrame:
    """Identified engagement actions by campaign, with nurture email rates and opt-outs."""
    s = snap(D, as_of)
    t = s.interactions.pivot_table(index="campaign_id", columns="event_type", values="person_id",
                                   aggfunc="nunique", fill_value=0)
    for c in ["nurture_email_sent", "nurture_email_opened", "nurture_email_clicked", "opted_out",
              "page_visit", "brochure_download", "registration_start", "event_question_submitted"]:
        if c not in t.columns:
            t[c] = 0
    t["email_open_rate"] = t["nurture_email_opened"] / t["nurture_email_sent"].replace(0, np.nan)
    t["email_click_rate"] = t["nurture_email_clicked"] / t["nurture_email_sent"].replace(0, np.nan)
    t = t.reset_index()
    t["campaign_name"] = t["campaign_id"].map(D.campaign_names)
    return t


def funnel_by_campaign(D: Data, as_of: date) -> pd.DataFrame:
    """Stage-to-stage conversion per campaign, and the weakest stage (the bottleneck)."""
    t = campaign_table(D, as_of)
    e = engagement(D, as_of).set_index("campaign_id")
    t["reg_start_people"] = t["campaign_id"].map(e["registration_start"]).fillna(0).astype(int)
    stages = [("identified", "registered", "Identified -> Registered"),
              ("registered", "confirmed", "Registered -> Confirmed")]
    if snap(D, as_of).event_started:
        stages.append(("registered", "visitors", "Registered -> Visited"))
    rows = []
    for _, r in t.iterrows():
        row = {"campaign_id": r["campaign_id"], "campaign_name": r["campaign_name"]}
        for a, b, label in stages:
            row[label] = r[b] / r[a] if r[a] else np.nan
        rows.append(row)
    out = pd.DataFrame(rows)
    labels = [s[2] for s in stages]
    avg = {l: out[l].mean() for l in labels}
    out["bottleneck"] = out.apply(lambda r: min(labels, key=lambda l: (r[l] - avg[l]) if not pd.isna(r[l]) else 9), axis=1)
    return out


# --------------------------------------------------------------------------- data dictionary
DATA_LIMITS = [
    "No demographics: no age, gender, college, city or course for any person.",
    "No ticket price or revenue; the festival appears free to attend in this data.",
    "Reach, impressions and clicks are anonymous platform counts; summing them does not give unique people.",
    "Attribution is the recorded acquisition source (one campaign per person); no multi-touch attribution.",
    "No per-campaign targets; only overall targets (identified people, registrations, visitors, budget).",
    "No venue capacity or gate throughput data; capacity in the planner is an assumption.",
    "No cost data for organic word-of-mouth or walk-ins (125 walk-ins have no campaign).",
    "Spend is posted ledger amounts, not platform-delivered spend; no tax.",
    "Only one festival edition (2025); no year-over-year history.",
]
