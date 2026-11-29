"""AI Growth Analyst & Copilot (Groq-hosted LLM with OpenAI-style tool calling).

Design rules that make it trustworthy:
1. The model never sees a data dump and never does arithmetic in its head. Every number
   comes from a tool that calls the same metric engine as the dashboard, and extra maths
   goes through the `calculate` tool.
2. Every tool call is recorded and shown under the answer ("How this was calculated").
3. Write actions (tasks, status changes, decisions) are only PROPOSED by the model. They
   are saved only after the user clicks Confirm in the UI.
4. Known gaps in the data are listed in a tool, so the model can say "the data cannot answer this".
"""
from __future__ import annotations

import ast
import json
import operator
import os
from dataclasses import dataclass, field
from datetime import date

import numpy as np
import pandas as pd

from . import metrics as M, model as G, tasks as T

DEFAULT_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
FALLBACK_MODELS = ["openai/gpt-oss-20b", "qwen/qwen3.8-27b"]
MAX_TOOL_ROUNDS = 8


# ------------------------------------------------------------------ helpers
def _clean(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return None if np.isnan(v) else round(float(v), 3)
    if isinstance(v, (pd.Timestamp, date)):
        return str(v)[:19]
    if v is pd.NaT:
        return None
    return v


def _records(df: pd.DataFrame, limit: int = 60) -> list[dict]:
    return [{k: _clean(v) for k, v in r.items()} for r in df.head(limit).to_dict("records")]


def _date(s: str | None, default: date) -> date:
    if not s:
        return default
    return pd.to_datetime(s).date()


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Mod: operator.mod}


def safe_calc(expr: str) -> float:
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("round", "min", "max", "abs"):
            return {"round": round, "min": min, "max": max, "abs": abs}[n.func.id](*[ev(a) for a in n.args])
        raise ValueError("Only numbers, + - * / ** %, parentheses and round/min/max/abs are allowed.")
    import re
    return ev(ast.parse(re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", expr), mode="eval"))


# ------------------------------------------------------------------ query tool
def _query_tables(D: M.Data, as_of: date) -> dict[str, pd.DataFrame]:
    s = M.snap(D, as_of)
    names = D.campaign_names
    st = s.status.assign(campaign_name=s.status["campaign_id"].map(names))
    return {
        "people": s.people.assign(campaign_name=s.people["first_campaign_id"].map(names)),
        "registrations": s.regs.assign(campaign_name=s.regs["campaign_id"].map(names)),
        "registration_status": st,
        "verified_visits": D.checkins[D.checkins["is_external"] & (D.checkins["occurred_at"] <= M.cutoff(as_of))
                                      & D.checkins["result"].eq("admitted") & D.checkins["verification"].eq("verified")]
                                      .assign(campaign_name=lambda x: x["campaign_id"].map(names),
                                              day=lambda x: x["occurred_at"].dt.date.astype(str)),
        "all_checkins": D.checkins[D.checkins["occurred_at"] <= M.cutoff(as_of)]
                          .assign(campaign_name=lambda x: x["campaign_id"].map(names)),
        "interactions": s.interactions.assign(campaign_name=s.interactions["campaign_id"].map(names)),
        "daily_marketing": s.daily.assign(campaign_name=s.daily["campaign_id"].map(names),
                                          week=s.daily["activity_date"].dt.to_period("W-SUN").dt.start_time.astype(str)),
    }


def query_records(D: M.Data, as_of: date, table: str, measure: str, column: str | None = None,
                  group_by: list | None = None, filters: list | None = None, limit: int = 40) -> dict:
    tables = _query_tables(D, as_of)
    if table not in tables:
        return {"error": f"Unknown table. Use one of {list(tables)}."}
    df = tables[table]
    for f in filters or []:
        col, op, val = f.get("column"), f.get("op", "eq"), f.get("value")
        if col not in df.columns:
            return {"error": f"Unknown column '{col}' in {table}. Columns: {list(df.columns)}"}
        c = df[col]
        if op == "eq":
            df = df[c.astype(str) == str(val)]
        elif op == "ne":
            df = df[c.astype(str) != str(val)]
        elif op == "in":
            df = df[c.astype(str).isin([str(x) for x in (val or [])])]
        elif op == "contains":
            df = df[c.astype(str).str.contains(str(val), case=False, na=False)]
        elif op in ("gte", "lte"):
            v = pd.to_datetime(val) if pd.api.types.is_datetime64_any_dtype(c) else float(val)
            df = df[c >= v] if op == "gte" else df[c <= v]
        else:
            return {"error": f"Unknown op '{op}'."}
    group_by = [g for g in (group_by or []) if g]
    for g in group_by:
        if g not in df.columns:
            return {"error": f"Unknown group_by column '{g}'. Columns: {list(df.columns)}"}
    if measure == "count_rows":
        res = df.groupby(group_by).size() if group_by else len(df)
    elif measure == "count_distinct_people":
        res = df.groupby(group_by)["person_id"].nunique() if group_by else df["person_id"].nunique()
    elif measure in ("sum", "mean"):
        if column not in df.columns:
            return {"error": f"'{measure}' needs a numeric column. Columns: {list(df.columns)}"}
        res = df.groupby(group_by)[column].agg(measure) if group_by else getattr(df[column], measure)()
    else:
        return {"error": "measure must be count_rows, count_distinct_people, sum or mean."}
    if isinstance(res, pd.Series):
        out = res.rename("value").reset_index().sort_values("value", ascending=False)
        return {"table": table, "as_of": str(as_of), "rows": _records(out, limit), "total_groups": len(out)}
    return {"table": table, "as_of": str(as_of), "value": _clean(res)}


# ------------------------------------------------------------------ tool registry
def _schema(props: dict, required: list | None = None) -> dict:
    return {"type": "object", "properties": props, "required": required or []}


AS_OF = {"type": "string", "description": "Snapshot date YYYY-MM-DD (end of day IST). Omit to use the dashboard's selected date."}
CAMPAIGN = {"type": "string", "description": "Campaign id like C02 (see describe_data for the list)."}

TOOLS = [
    ("describe_data", "Campaign ids, metric definitions, flag thresholds, targets and KNOWN DATA GAPS. Call when unsure whether the data can answer.", _schema({})),
    ("get_overview", "START HERE for headline numbers: visitors, registrations, confirmed, spend vs goals, funnel, projection, gap-to-goal split (registrations vs show-up vs walk-ins).", _schema({"as_of": AS_OF})),
    ("get_campaign_metrics", "All campaigns (or one): spend, registered, confirmed, visitors, cost per registration/confirmed/visitor, show-up, 14-day trend, Scale/Keep/Change/Stop flag + reason.", _schema({"as_of": AS_OF, "campaign_id": CAMPAIGN})),
    ("get_weekly_trend", "Weekly spend, registrations, cost per registration per campaign.", _schema({"as_of": AS_OF, "campaign_id": CAMPAIGN})),
    ("get_change_between", "Per campaign change between two dates: new spend, registrations, visitors, period cost per registration.", _schema({"start_date": {"type": "string"}, "end_date": {"type": "string"}}, ["start_date", "end_date"])),
    ("get_funnel_bottlenecks", "Stage conversion per campaign, weakest stage, email open/click rates, opt-outs.", _schema({"as_of": AS_OF})),
    ("get_cohort_show_up", "Show-up rate by registration week (after event start only).", _schema({"as_of": AS_OF})),
    ("run_budget_plan", "Planner with diminishing returns: optimal allocation for a budget, P10/P50/P90 visitors, vs keeping 2025 mix. Use for any what-if, re-allocation or expected-visitors question.",
     _schema({"total_budget_inr": {"type": "number"}, "reminders": {"type": "boolean", "description": "Include the WhatsApp reminder + QR ticket programme (INR 15,000)."},
              "pause_campaign_ids": {"type": "array", "items": {"type": "string"}}}, ["total_budget_inr"])),
    ("query_records", "Flexible count/sum for questions the other tools do NOT cover (use get_overview / get_campaign_metrics for headline KPIs). For any count of PEOPLE use measure=count_distinct_people; count_rows counts records/events (e.g. one person can have several admissions). Tables: people, registrations, registration_status (latest status per registration), verified_visits, all_checkins (includes denied/pending/internal), interactions (event_type: page_visit, brochure_download, registration_start, event_question_submitted, nurture_email_sent/opened/clicked, opted_out), daily_marketing.",
     _schema({"table": {"type": "string"}, "measure": {"type": "string", "enum": ["count_rows", "count_distinct_people", "sum", "mean"]},
              "column": {"type": "string", "description": "Numeric column for sum/mean."},
              "group_by": {"type": "array", "items": {"type": "string"}},
              "filters": {"type": "array", "items": {"type": "object", "properties": {"column": {"type": "string"}, "op": {"type": "string", "enum": ["eq", "ne", "in", "contains", "gte", "lte"]}, "value": {"type": "string"}}}},
              "as_of": AS_OF}, ["table", "measure"])),
    ("calculate", "Exact arithmetic for any derived number (differences, ratios, %).", _schema({"expression": {"type": "string", "description": "e.g. (2200-2050)/2200*100"}}, ["expression"])),
    ("list_tasks", "Tasks (owner, due, status, KPI) and each task's KPI before vs after.", _schema({"as_of": AS_OF})),
    ("get_decision_log", "Logged decisions with evidence.", _schema({})),
    ("propose_task", "Propose a task (saved only after user confirms). Link a campaign and KPI.",
     _schema({"title": {"type": "string"}, "owner_name": {"type": "string"}, "due_date": {"type": "string"},
              "campaign_id": CAMPAIGN, "priority": {"type": "string", "enum": T.PRIORITIES},
              "kpi": {"type": "string", "enum": list(M.KPI_LABELS)}, "reason": {"type": "string"}},
             ["title", "owner_name", "due_date", "reason"])),
    ("propose_task_update", "Propose a task status/owner/due change (needs confirmation).",
     _schema({"task_id": {"type": "integer"}, "status": {"type": "string", "enum": T.TASK_STATUSES},
              "owner_name": {"type": "string"}, "due_date": {"type": "string"}, "reason": {"type": "string"}}, ["task_id", "reason"])),
    ("propose_campaign_status", "Propose a campaign status change (needs confirmation).",
     _schema({"campaign_id": CAMPAIGN, "status": {"type": "string", "enum": T.CAMPAIGN_STATUSES}, "reason": {"type": "string"}}, ["campaign_id", "status", "reason"])),
    ("propose_decision", "Propose logging a decision with evidence (needs confirmation).",
     _schema({"decision": {"type": "string", "enum": T.DECISIONS}, "evidence": {"type": "string"}, "campaign_id": CAMPAIGN}, ["decision", "evidence"])),
]


@dataclass
class Ctx:
    D: M.Data
    as_of: date
    pending: list = field(default_factory=list)   # proposals waiting for user confirmation


def run_tool(name: str, args: dict, ctx: Ctx):
    D, a = ctx.D, args or {}
    as_of = _date(a.get("as_of"), ctx.as_of)
    if as_of > D.history_end or as_of < D.history_start:
        return {"error": f"Date outside the data ({D.history_start} to {D.history_end})."}
    if name == "describe_data":
        return {
            "selected_as_of": str(ctx.as_of), "event": {k: str(v) for k, v in D.event.items()},
            "campaigns": _records(D.campaigns[["campaign_id", "campaign_name", "channel", "owner_name"]]),
            "targets_history": _records(D.targets),
            "definitions": {
                "visitor": "Distinct EXTERNAL person with an admitted AND verified check-in (multiple admissions count once; denied/pending/unverified and internal/staff/test excluded).",
                "registered": "Distinct external people with a registration created on or before the date.",
                "confirmed": "Latest registration status on or before the date is 'confirmed'.",
                "show_up_rate": "Registered people who became verified visitors / registered people (walk-ins excluded).",
                "spend": "Net posted marketing ledger in INR (vendor credits negative), deduplicated.",
                "walk_in": "Verified visitor without a registration; no campaign attribution.",
                "attribution": "The campaign recorded as acquisition source; one campaign per person.",
            },
            "flag_thresholds": M.THRESHOLDS,
            "kpis_for_tasks": M.KPI_LABELS,
            "known_data_gaps": M.DATA_LIMITS,
        }
    if name == "get_overview":
        h = M.headline(D, as_of)
        note = {} if h["event_started"] else {"attendance_note": (
            f"The event starts {D.event_start}; on {as_of} NOBODY has attended yet. Confirmed registrations are NOT attendees. "
            "Attendance is unknown: say so, and only give the run-rate projection, labelled as a projection.")}
        return {**note, "headline": {k: _clean(v) for k, v in h.items()},
                "funnel": _records(M.funnel(D, as_of)),
                "projection": {k: _clean(v) for k, v in M.projection(D, as_of).items()},
                "gap_to_visitor_goal": M.gap_decomposition(D, as_of)}
    if name == "get_campaign_metrics":
        t = M.campaign_table(D, as_of).drop(columns=["impressions", "landing_sessions", "cpr_prev_14d", "channel", "outcome_share"])
        if a.get("campaign_id"):
            t = t[t["campaign_id"] == a["campaign_id"]]
        plan = T.campaign_plan()[["campaign_id", "status", "planned_budget_inr"]].rename(columns={"status": "plan_status"})
        return {"as_of": str(as_of), "rows": _records(t.merge(plan, on="campaign_id", how="left"))}
    if name == "get_weekly_trend":
        w = M.weekly(D, as_of)
        if a.get("campaign_id"):
            w = w[w["campaign_id"] == a["campaign_id"]]
        return {"as_of": str(as_of), "rows": _records(w, 120)}
    if name == "get_change_between":
        s, e = _date(a.get("start_date"), D.history_start), _date(a.get("end_date"), ctx.as_of)
        return {"start": str(s), "end": str(e), "rows": _records(M.change_between(D, s, e))}
    if name == "get_funnel_bottlenecks":
        e = M.engagement(D, as_of)[["campaign_name", "nurture_email_sent", "email_open_rate", "email_click_rate", "opted_out", "brochure_download"]]
        return {"as_of": str(as_of), "conversion": _records(M.funnel_by_campaign(D, as_of)), "engagement": _records(e)}
    if name == "get_cohort_show_up":
        if as_of < D.event_start:
            return {"error": "The event has not started at this date, so show-up is unknown."}
        return {"rows": _records(M.cohort_show_up(D, as_of))}
    if name == "run_budget_plan":
        s = G.plan_summary(D, float(a["total_budget_inr"]), bool(a.get("reminders", True)), paused=a.get("pause_campaign_ids"))
        alloc = s["optimised"]["allocation"][["campaign_name", "spend_2025", "spend_plan", "visitors", "cost_per_visitor", "marginal_cost_per_visitor", "at_cap"]]
        return {"budget": s["budget"], "reminders": s["reminders"], "allocation": _records(alloc),
                "expected_visitors_mid": round(s["optimised"]["total_visitors"]),
                "range_p10_p50_p90": [round(s["range"][k]) for k in ("p10", "p50", "p90")],
                "same_budget_2025_mix_visitors": round(s["same_mix"]["total_visitors"]),
                "sensitivity": _records(s["sensitivity"][["assumption", "low", "high"]]),
                "assumptions": {"beta_by_channel": {c.campaign_name: [c.beta, c.beta_note] for c in s["channels"]},
                                "spend_cap": f"{G.CAP_MULTIPLIER}x 2025 spend per channel", "reminder_cost_inr": G.REMINDER_COST_INR,
                                "reminder_uplift_pp_low_mid_high": [x * 100 for x in G.REMINDER_UPLIFT],
                                "walk_ins_low_mid_high": G.WALK_INS,
                                "note": "Curves are fitted to one season of data; treat as planning estimates, not facts."}}
    if name == "query_records":
        return query_records(D, as_of, a.get("table"), a.get("measure"), a.get("column"), a.get("group_by"), a.get("filters"))
    if name == "calculate":
        try:
            return {"expression": a.get("expression"), "result": round(safe_calc(str(a.get("expression"))), 6)}
        except Exception as e:  # noqa: BLE001
            return {"error": str(e)}
    if name == "list_tasks":
        return {"tasks": _records(T.list_tasks()), "impact": _records(T.task_impact(D, as_of))}
    if name == "get_decision_log":
        return {"decisions": _records(T.list_decisions())}
    if name.startswith("propose_"):
        if a.get("campaign_id") and a["campaign_id"] not in D.campaign_names:
            return {"error": f"Unknown campaign_id {a['campaign_id']}."}
        owners = dict(zip(D.campaigns["campaign_id"], D.campaigns["owner_name"]))
        if a.get("owner_name") and a["owner_name"] not in set(owners.values()) | {"Growth lead"}:
            hint = f" The owner of {a['campaign_id']} is {owners[a['campaign_id']]}." if a.get("campaign_id") else ""
            return {"error": f"Unknown owner '{a['owner_name']}'.{hint} Known owners: {sorted(set(owners.values()))}. Propose again with a real owner."}
        ctx.pending.append({"type": name, "args": a})
        return {"status": "pending_user_confirmation",
                "message": "Shown to the user with Confirm / Cancel buttons. Not saved yet."}
    return {"error": f"Unknown tool {name}"}


def apply_proposal(p: dict, as_of: date) -> str:
    """Called by the UI after the user clicks Confirm."""
    a = p["args"]
    if p["type"] == "propose_task":
        tid = T.create_task(a["title"], a.get("owner_name"), a.get("due_date"), a.get("campaign_id"),
                            a.get("priority", "Medium"), a.get("kpi"), str(as_of), "copilot", a.get("reason", ""))
        return f"Task #{tid} created."
    if p["type"] == "propose_task_update":
        fields = {k: a[k] for k in ("status", "owner_name", "due_date") if a.get(k)}
        T.update_task(int(a["task_id"]), **fields)
        return f"Task #{a['task_id']} updated."
    if p["type"] == "propose_campaign_status":
        plan = T.campaign_plan()
        plan.loc[plan["campaign_id"] == a["campaign_id"], "status"] = a["status"]
        T.save_campaign_plan(plan, str(as_of), "Copilot (confirmed by user)")
        return f"Campaign {a['campaign_id']} set to {a['status']}."
    if p["type"] == "propose_decision":
        did = T.log_decision(a["decision"], a["evidence"], str(as_of), a.get("campaign_id"), "Copilot (confirmed by user)")
        return f"Decision #{did} logged."
    return "Unknown proposal."


# ------------------------------------------------------------------ prompt + loop
def system_prompt(D: M.Data, as_of: date) -> str:
    h = M.headline(D, as_of)
    camps = ", ".join(f"{k}={v}" for k, v in D.campaign_names.items())
    return f"""You are the Growth Analyst & Copilot inside the CampusFest Growth Center (attendee growth).
The team selected the snapshot date {as_of} (end of day IST). Event: {D.event_start} to {D.event_end}. Data covers {D.history_start} to {D.history_end}.
Active target plan at this date: {h['target_version']}. Campaigns: {camps}.

RULES
1. Ground every number in a tool result from THIS app. Never use outside or generic marketing knowledge as data.
2. Do not do arithmetic yourself. For any number not directly returned (difference, %, ratio, projection) call `calculate`.
3. Default to the selected date unless the user names another date. If the event has not started at that date, NOBODY has attended: say attendance is not known yet (confirmed registrations are not attendees), then optionally give the projection, labelled as a projection.
4. Separate **Evidence** (from data) from **Assumption / judgement**. Planner outputs are model estimates; say so.
5. If the data cannot answer (check `describe_data` known_data_gaps, e.g. gender, age, college, revenue), say plainly: "The data cannot answer this", explain why, and suggest what data would be needed. Never guess.
6. If a question is ambiguous (e.g. 'visitors' could mean unique people or check-in events), state the definition you used or ask one short clarifying question.
7. Recommendations: what to do, why (numbers), expected effect, which KPI to watch and the threshold to scale/change/stop.
8. To act, use propose_* tools. Never claim something is saved; the user must click Confirm. Suggest an owner from the campaign owner and a realistic due date relative to the selected date.
9. Use the conversation history for follow-up questions ("and last week?", "why?").
10. Be concise: short answer first, then bullets or a small markdown table. Format money as INR with thousands separators.
11. Efficiency: to compare campaigns call get_campaign_metrics ONCE without campaign_id. Use at most 3 tool calls unless the question truly needs more.
12. Any "how many visitors would we get / where should money go / what if budget" answer MUST come from run_budget_plan. Never extrapolate cost per visitor linearly: returns diminish.
"""


def _tool_specs() -> list[dict]:
    return [{"type": "function", "function": {"name": n, "description": d, "parameters": sch}} for n, d, sch in TOOLS]


REASONING = os.getenv("COPILOT_REASONING", "low")


def _wait_seconds(err) -> float:
    """Seconds until the token bucket refills, from Groq's rate-limit headers."""
    import re
    h = getattr(getattr(err, "response", None), "headers", {}) or {}
    for k in ("retry-after", "x-ratelimit-reset-tokens"):
        v = h.get(k)
        if v:
            m = re.match(r"(?:(\d+)m)?([\d.]+)s?", str(v))
            if m:
                return float(m.group(1) or 0) * 60 + float(m.group(2))
    return 20.0


def _call(client, models: list, messages: list, preferred: str | None):
    """One completion. On a rate limit, switch to the next model (each has its own quota);
    if every model is limited, wait for the quota to refill (max 65 s) and try again once."""
    import time
    from groq import BadRequestError, NotFoundError, RateLimitError
    order = ([preferred] + [m for m in models if m != preferred]) if preferred else models
    last = None
    for cycle in range(2):
        waits = []
        for m in order:
            kw = {"reasoning_effort": REASONING} if m.startswith("openai/gpt-oss") else {}
            try:
                r = client.chat.completions.create(model=m, messages=messages, tools=_tool_specs(), tool_choice="auto",
                                                   temperature=0.2, max_tokens=2048, **kw)
                return r, m
            except RateLimitError as e:
                last = e
                waits.append(_wait_seconds(e))
            except NotFoundError as e:
                last = e
            except BadRequestError as e:
                last = e
                msg = str(e).lower()
                if "tool_use_failed" in msg or "failed to call a function" in msg:
                    messages = messages + [{"role": "user", "content": "Your last tool call was malformed. Call the tool again with valid JSON arguments."}]
                    try:
                        return client.chat.completions.create(model=m, messages=messages, tools=_tool_specs(),
                                                              tool_choice="auto", temperature=0.2, max_tokens=2048, **kw), m
                    except Exception as e2:  # noqa: BLE001
                        last = e2
                elif not ("model" in msg and ("decommission" in msg or "not exist" in msg or "not found" in msg)):
                    raise
        if cycle == 0 and waits:
            time.sleep(min(min(waits) + 1, 65))
    raise last


def friendly_error(e: Exception) -> str:
    """Turn API failures into a message a reviewer understands (the raw error is kept at the end)."""
    msg = str(e)
    low = msg.lower()
    if "rate limit" in low or "429" in low or "rate_limit" in low:
        return ("⏳ The free AI quota is busy right now (Groq free tier: 8,000 tokens per minute). "
                "Please wait about a minute and ask again. Every other page works without the AI.")
    if "401" in low or "invalid api key" in low or "authentication" in low:
        return "🔑 The AI key was rejected. Check GROQ_API_KEY in .env or Streamlit secrets."
    if "connection" in low or "timeout" in low:
        return "🌐 Could not reach the AI service. Check the internet connection and try again."
    return f"The AI service returned an error, so nothing was changed. Please try again. (details: {msg[:200]})"


def _prune(history: list) -> list:
    """Keep follow-up context but drop raw tool traffic from earlier turns (saves tokens)."""
    last_user = max((i for i, m in enumerate(history) if m["role"] == "user"), default=0)
    out = []
    for i, m in enumerate(history):
        if i < last_user and (m["role"] == "tool" or m.get("tool_calls")):
            continue
        out.append(m)
    return out


def chat(history: list, user_msg: str, ctx: Ctx, api_key: str | None = None) -> dict:
    """Run one user turn. `history` is a list of OpenAI-style message dicts (mutated in place).

    Returns {"text": answer, "trace": [tool calls], "pending": [proposals], "model": model_used}.
    """
    from groq import Groq

    key = api_key or os.getenv("GROQ_API_KEY")
    if not key:
        return {"text": "No Groq API key found. Add GROQ_API_KEY to the .env file (https://console.groq.com/keys) and restart.",
                "trace": [], "pending": [], "model": None}
    client = Groq(api_key=key)
    history.append({"role": "user", "content": user_msg})
    trace, model_used = [], None
    models = [DEFAULT_MODEL] + [m for m in FALLBACK_MODELS if m != DEFAULT_MODEL]
    for _ in range(MAX_TOOL_ROUNDS + 1):
        messages = [{"role": "system", "content": system_prompt(ctx.D, ctx.as_of)}] + _prune(history)
        try:
            resp, model_used = _call(client, models, messages, model_used)
        except Exception as e:  # noqa: BLE001
            return {"text": friendly_error(e), "trace": trace, "pending": ctx.pending, "model": model_used}
        msg = resp.choices[0].message
        calls = msg.tool_calls or []
        if not calls:
            text = (msg.content or "").strip() or "(no text)"
            history.append({"role": "assistant", "content": text})
            return {"text": text, "trace": trace, "pending": ctx.pending, "model": model_used}
        history.append({"role": "assistant", "content": msg.content or "",
                        "tool_calls": [{"id": c.id, "type": "function",
                                        "function": {"name": c.function.name, "arguments": c.function.arguments or "{}"}}
                                       for c in calls]})
        for c in calls:
            try:
                args = json.loads(c.function.arguments or "{}") or {}
                result = run_tool(c.function.name, args, ctx)
            except Exception as e:  # noqa: BLE001
                args, result = {"raw": c.function.arguments}, {"error": f"{type(e).__name__}: {e}"}
            trace.append({"tool": c.function.name, "args": args, "result": result})
            history.append({"role": "tool", "tool_call_id": c.id, "content": json.dumps(result, default=str, separators=(",", ":"))})
    return {"text": "Stopped after too many tool calls. Please narrow the question.", "trace": trace,
            "pending": ctx.pending, "model": model_used}
