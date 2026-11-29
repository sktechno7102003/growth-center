"""Growth model for the next edition: response curves, budget optimizer, uncertainty range.

Kept deliberately simple so a reviewer can check it by hand:

    visitors_c(S) = min( V0_c * (S / S0_c) ** beta_c ,  S * 1.5 * V0_c / S0_c )
                    (diminishing returns when beta < 1; efficiency never more than 1.5x 2025)

S0_c, V0_c, R0_c come from the 2025 data (computed live, so edited data flows through).
beta_c is an ASSUMPTION per channel type, backed by evidence where the data shows it
(for example Paid Social's cost per registration roughly tripling between February and March).
Spend is capped at CAP_MULTIPLIER x 2025 spend because we have no evidence beyond that.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date

import numpy as np
import pandas as pd

from . import metrics as M

CAP_MULTIPLIER = 2.5
STEP_INR = 1000
MAX_EFFICIENCY_GAIN = 1.5   # at low spend a channel can be at most 1.5x as efficient as in 2025 (assumption)

# beta = elasticity of outcomes to spend. 1.0 = linear, lower = saturates faster.
BETA = {
    "paid_social": (0.45, "Evidence: cost per registration rose ~3x from Feb to Mar at the same weekly spend (ad fatigue)."),
    "creators": (0.50, "Assumption: creator audiences overlap; each extra creator reaches fewer new students."),
    "ambassadors": (0.70, "Assumption: more ambassadors = more colleges covered; scales until good ambassadors run out."),
    "college_partners": (0.75, "Assumption: each new club partnership adds a fresh group; best show-up (86%) in 2025."),
    "referrals": (0.70, "Assumption: reward-driven referrals scale with the registrant base, then flatten."),
    "community": (0.60, "Assumption: limited number of student communities; opt-outs rise with frequency."),
    "organic": (0.35, "Assumption: SEO/listing spend has weak, slow returns; most organic demand is not bought."),
}
DEFAULT_BETA = (0.6, "Assumption: generic channel.")

# Levers outside channel spend
REMINDER_COST_INR = 15000          # WhatsApp reminders + QR tickets for all registrants (assumption)
REMINDER_UPLIFT = (0.02, 0.06, 0.10)  # show-up uplift low / mid / high (assumption, to be tested with a holdout)
WALK_INS = (80, 125, 200)          # low / mid (2025 actual) / high


@dataclass
class Channel:
    campaign_id: str
    campaign_name: str
    channel: str
    spend0: float
    registered0: float
    visitors0: float
    show_up0: float
    beta: float
    beta_note: str
    evidence_cpr_early: float | None
    evidence_cpr_late: float | None


def baseline_channels(D: M.Data) -> list[Channel]:
    as_of = D.history_end
    t = M.campaign_table(D, as_of)
    w = M.weekly(D, as_of)
    mid = pd.Timestamp(D.history_start) + (pd.Timestamp(D.event_start) - pd.Timestamp(D.history_start)) / 2
    out = []
    for _, r in t.iterrows():
        b, note = BETA.get(r["channel"], DEFAULT_BETA)
        cw = w[w["campaign_id"] == r["campaign_id"]]
        early, late = cw[cw["week"] < mid], cw[cw["week"] >= mid]
        cpr = lambda x: (x["spend_inr"].sum() / x["registrations"].sum()) if x["registrations"].sum() else None
        out.append(Channel(r["campaign_id"], r["campaign_name"], r["channel"], float(r["spend_inr"]),
                           float(r["registered"]), float(r["visitors"]),
                           float(r["show_up_rate"]) if not pd.isna(r["show_up_rate"]) else 0.69,
                           b, note, cpr(early), cpr(late)))
    return out


def channel_visitors(ch: Channel, spend: float, beta: float | None = None, scale: float = 1.0) -> float:
    if ch.spend0 <= 0 or spend <= 0:
        return 0.0
    b = ch.beta if beta is None else beta
    curve = ch.visitors0 * (spend / ch.spend0) ** b
    return scale * min(curve, spend * MAX_EFFICIENCY_GAIN * ch.visitors0 / ch.spend0)


def channel_registrations(ch: Channel, spend: float, beta: float | None = None, scale: float = 1.0) -> float:
    if ch.spend0 <= 0 or spend <= 0:
        return 0.0
    b = ch.beta if beta is None else beta
    curve = ch.registered0 * (spend / ch.spend0) ** b
    return scale * min(curve, spend * MAX_EFFICIENCY_GAIN * ch.registered0 / ch.spend0)


def optimise(channels: list[Channel], budget: float, reminders: bool = True,
             caps: dict | None = None, floors: dict | None = None, paused: set | None = None) -> dict:
    """Greedy allocation in STEP_INR steps to the channel with the highest marginal visitors."""
    caps = caps or {}
    floors = floors or {}
    paused = paused or set()
    spend_budget = budget - (REMINDER_COST_INR if reminders else 0)
    alloc = {c.campaign_id: float(floors.get(c.campaign_id, 0)) for c in channels}
    remaining = spend_budget - sum(alloc.values())
    cap = {c.campaign_id: caps.get(c.campaign_id, CAP_MULTIPLIER * c.spend0) for c in channels}
    while remaining >= STEP_INR:
        best, gain = None, 0.0
        for c in channels:
            if c.campaign_id in paused or alloc[c.campaign_id] + STEP_INR > cap[c.campaign_id]:
                continue
            g = channel_visitors(c, alloc[c.campaign_id] + STEP_INR) - channel_visitors(c, alloc[c.campaign_id])
            if g > gain:
                best, gain = c.campaign_id, g
        if best is None:
            break
        alloc[best] += STEP_INR
        remaining -= STEP_INR
    return evaluate(channels, alloc, reminders, unspent=remaining)


def evaluate(channels: list[Channel], alloc: dict, reminders: bool, unspent: float = 0.0,
             uplift: float = REMINDER_UPLIFT[1], walk_ins: float = WALK_INS[1]) -> dict:
    rows = []
    for c in channels:
        s = alloc.get(c.campaign_id, 0.0)
        v = channel_visitors(c, s)
        r = channel_registrations(c, s)
        marginal = (channel_visitors(c, s + STEP_INR) - v) if s > 0 else None
        rows.append({"campaign_id": c.campaign_id, "campaign_name": c.campaign_name, "channel": c.channel,
                     "spend_2025": c.spend0, "spend_plan": s, "change_vs_2025": s - c.spend0,
                     "registrations": r, "visitors": v,
                     "cost_per_visitor": s / v if v else None,
                     "marginal_cost_per_visitor": (STEP_INR / marginal) if marginal else None,
                     "beta": c.beta, "at_cap": s >= CAP_MULTIPLIER * c.spend0 - 1})
    df = pd.DataFrame(rows)
    regs = df["registrations"].sum()
    reminder_gain = regs * uplift if reminders else 0.0
    total = df["visitors"].sum() + reminder_gain + walk_ins
    spent = df["spend_plan"].sum() + (REMINDER_COST_INR if reminders else 0)
    return {"allocation": df, "channel_visitors": df["visitors"].sum(), "registrations": regs,
            "reminder_visitors": reminder_gain, "walk_ins": walk_ins, "total_visitors": total,
            "spend": spent, "unspent": unspent, "reminders": reminders,
            "cost_per_visitor": spent / total if total else None}


def proportional_plan(channels: list[Channel], budget: float, reminders: bool = False) -> dict:
    """Same budget, 2025 channel mix (the 'do what we did, just more' plan)."""
    base = sum(c.spend0 for c in channels)
    spend_budget = budget - (REMINDER_COST_INR if reminders else 0)
    alloc = {c.campaign_id: spend_budget * c.spend0 / base for c in channels}
    return evaluate(channels, alloc, reminders)


def monte_carlo(channels: list[Channel], alloc: dict, reminders: bool, n: int = 2000, seed: int = 7) -> dict:
    """Vary the assumptions together and report P10 / P50 / P90 of total visitors."""
    rng = np.random.default_rng(seed)
    totals = np.zeros(n)
    for i in range(n):
        vis, regs = 0.0, 0.0
        for c in channels:
            s = alloc.get(c.campaign_id, 0.0)
            b = float(np.clip(rng.uniform(c.beta - 0.15, c.beta + 0.15), 0.2, 1.0))
            scale = float(rng.normal(1.0, 0.10))
            vis += channel_visitors(c, s, b, scale)
            regs += channel_registrations(c, s, b, scale)
        up = rng.uniform(REMINDER_UPLIFT[0], REMINDER_UPLIFT[2]) if reminders else 0.0
        walk = rng.uniform(WALK_INS[0], WALK_INS[2])
        totals[i] = vis + regs * up + walk
    p10, p50, p90 = np.percentile(totals, [10, 50, 90])
    return {"p10": float(p10), "p50": float(p50), "p90": float(p90), "samples": totals}


def sensitivity(channels: list[Channel], alloc: dict, reminders: bool) -> pd.DataFrame:
    """Tornado: swing one assumption group low/high, others at mid."""
    def total(beta_shift=0.0, scale=1.0, uplift=REMINDER_UPLIFT[1], walk=WALK_INS[1]):
        vis = regs = 0.0
        for c in channels:
            s = alloc.get(c.campaign_id, 0.0)
            b = float(np.clip(c.beta + beta_shift, 0.2, 1.0))
            vis += channel_visitors(c, s, b, scale)
            regs += channel_registrations(c, s, b, scale)
        return vis + (regs * uplift if reminders else 0) + walk
    mid = total()
    rows = [
        ("Diminishing returns (beta +/-0.15)", total(beta_shift=-0.15), total(beta_shift=0.15)),
        ("Channel demand vs 2025 (+/-10%)", total(scale=0.9), total(scale=1.1)),
        ("Walk-ins (80 to 200)", total(walk=WALK_INS[0]), total(walk=WALK_INS[2])),
    ]
    if reminders:
        rows.append(("Reminder uplift (2 to 10 pp)", total(uplift=REMINDER_UPLIFT[0]), total(uplift=REMINDER_UPLIFT[2])))
    df = pd.DataFrame(rows, columns=["assumption", "low", "high"])
    df["mid"] = mid
    df["swing"] = df["high"] - df["low"]
    return df.sort_values("swing", ascending=True)


def gate_check(D: M.Data, projected_visitors: float, gates: int = 6, scans_per_gate_hour: int = 300) -> dict:
    """Peak-hour load from 2025 check-in timing, scaled to the projected crowd (gate numbers are assumptions)."""
    ck = D.checkins[D.checkins["result"].eq("admitted") & D.checkins["verification"].eq("verified") & D.checkins["is_external"]]
    first = ck.sort_values("occurred_at").groupby("person_id").head(1)
    if first.empty:
        return {}
    by_hour = first.groupby(first["occurred_at"].dt.floor("h")).size()
    peak_2025 = int(by_hour.max())
    share = peak_2025 / len(first)
    proj_peak = projected_visitors * share
    capacity = gates * scans_per_gate_hour
    return {"peak_hour_2025": peak_2025, "peak_hour_time_2025": str(by_hour.idxmax()),
            "peak_share": share, "projected_peak_hour": proj_peak, "gate_capacity_per_hour": capacity,
            "ok": proj_peak <= capacity}


def plan_summary(D: M.Data, budget: float = 300000, reminders: bool = True, venue_capacity: int = 5000,
                 paused: list | None = None, caps: dict | None = None) -> dict:
    """Everything the planner page and the copilot need, in one call."""
    ch = baseline_channels(D)
    opt = optimise(ch, budget, reminders, caps=caps, paused=set(paused or []))
    alloc = dict(zip(opt["allocation"]["campaign_id"], opt["allocation"]["spend_plan"]))
    mc = monte_carlo(ch, alloc, reminders)
    same_mix = proportional_plan(ch, budget, reminders=False)
    gate = gate_check(D, mc["p50"])
    return {"channels": ch, "optimised": opt, "same_mix": same_mix, "range": mc,
            "sensitivity": sensitivity(ch, alloc, reminders), "gate": gate,
            "venue_capacity": venue_capacity, "over_capacity": mc["p90"] > venue_capacity,
            "budget": budget, "reminders": reminders}
