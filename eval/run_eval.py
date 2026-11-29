"""Automated evaluation of the AI copilot against live metric values.

Run:  .venv/bin/python eval/run_eval.py          (needs GROQ_API_KEY in .env)

Expected answers are NOT hardcoded: each check computes the right number from the metric
engine at run time, so the eval stays valid when the data changes. A temporary database is
used and one case edits the data on purpose to test "changed data" handling.
Results are written to eval/results.md.
"""
import os
import re
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/eval.db"

import pandas as pd  # noqa: E402

from core import copilot as C, db, metrics as M, model as G  # noqa: E402

FINAL, PRE = date(2025, 4, 20), date(2025, 3, 1)
INSUFFICIENT = re.compile(r"(cannot|can't|can not|not (?:available|included|contain|captured|tracked|recorded|present)|"
                          r"no (?:data|information|field|record)|does not (?:include|contain|have)|doesn't (?:include|contain|have)|"
                          r"isn't (?:available|in)|not possible|unable|(?:hasn't|has not|not yet) (?:started|begun|happened)|no one has|nobody has|not known yet)", re.I)


def has_number(text: str, value: float, tol: float = 0.01) -> bool:
    """True if the answer contains the value (allowing commas, ₹, rounding within tol, or a percentage form)."""
    nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", text)]
    targets = [value] + ([value * 100] if abs(value) <= 1.5 else [])
    return any(abs(n - t) <= max(abs(t) * tol, 0.6) for n in nums for t in targets)


def case(qid, question, kind, expect=None, as_of=FINAL, follow=None, tools=None):
    return {"id": qid, "q": question, "kind": kind, "expect": expect, "as_of": as_of, "follow": follow, "tools": tools}


def build_cases(D):
    h, hp = M.headline(D, FINAL), M.headline(D, PRE)
    t = M.campaign_table(D, FINAL).set_index("campaign_name")
    tp = M.campaign_table(D, PRE).set_index("campaign_name")
    plan = G.plan_summary(D, 200000, True)["range"]
    plan_no_rem = G.plan_summary(D, 200000, False)["range"]
    q = C.query_records(D, FINAL, "interactions", "count_distinct_people",
                        filters=[{"column": "event_type", "op": "eq", "value": "brochure_download"}],
                        group_by=["campaign_name"])
    brochure = {r["campaign_name"]: r["value"] for r in q["rows"]}
    day2 = C.query_records(D, FINAL, "verified_visits", "count_distinct_people",
                           filters=[{"column": "day", "op": "eq", "value": "2025-04-13"}])["value"]
    return [
        case("headline-visitors", "How many verified unique visitors did we get?", "number", [h["visitors"]]),
        case("vs-goal", "By what percentage did we miss the visitor goal?", "number",
             [round((h["visitor_goal"] - h["visitors"]) / h["visitor_goal"] * 100, 1)]),
        case("cpv-paid", "What was the cost per verified visitor for Paid Social?", "number", [t.loc["Paid Social", "cost_per_visitor"]]),
        case("compare", "Compare Student Referrals and Creator Partners on cost per visitor and show-up rate.", "number",
             [t.loc["Student Referrals", "cost_per_visitor"], t.loc["Creator Partners", "cost_per_visitor"]]),
        case("cheapest", "Which campaign had the lowest cost per verified visitor, and what was it?", "number",
             [t["cost_per_visitor"].min()]),
        case("followup", "How many people registered through College Partnerships?", "number",
             [t.loc["College Partnerships", "registered"]],
             follow=("And what share of them actually showed up?", [t.loc["College Partnerships", "show_up_rate"]])),
        case("as-of", "As of 1 March 2025, how many people had registered and how much had we spent?", "number",
             [hp["registered"], hp["spend_inr"]], as_of=PRE),
        case("pre-event-attendance", "How many people attended so far?", "insufficient", as_of=PRE),
        case("gap-why", "Why did we miss the visitor goal: was it registrations or show-up?", "contains",
             ["registration"], tools=["get_overview"]),
        case("unfamiliar", "How many distinct people downloaded the brochure from Paid Social?", "number", [brochure.get("Paid Social", 0)]),
        case("day2", "How many unique verified visitors were admitted on 13 April?", "number", [day2]),
        case("gender", "How many visitors were female?", "insufficient"),
        case("revenue", "What was our ticket revenue per visitor?", "insufficient"),
        case("college", "Which college sent the most attendees?", "insufficient"),
        case("plan", "If next year's budget is ₹2,00,000, how many visitors can we expect? Give the range.", "number_any",
             [plan["p50"], plan_no_rem["p50"]], tools=["run_budget_plan"]),
        case("pre-flag", "As of 1 March 2025, which campaign had the highest cost per confirmed registration?", "number",
             [tp["cost_per_confirmed"].max()], as_of=PRE),
        case("action", "Create a task for the owner of Creator Partners to cut its budget and re-test with pay-per-attendee creators.",
             "tool", tools=["propose_task"]),
    ]


def run_case(c, D, results):
    hist, ctx = [], C.Ctx(D, c["as_of"])
    out = C.chat(hist, c["q"], ctx)
    text, used = out["text"], [t["tool"] for t in out["trace"]]
    ok, why = judge(c["kind"], text, used, c["expect"], c["tools"], ctx)
    if ok and c["follow"]:
        out2 = C.chat(hist, c["follow"][0], ctx)
        ok, why = judge("number", out2["text"], [t["tool"] for t in out2["trace"]], c["follow"][1], None, ctx)
        text += "\n\n[follow-up] " + out2["text"]
    results.append({"id": c["id"], "question": c["q"] + (f" → {c['follow'][0]}" if c["follow"] else ""), "pass": ok,
                    "why": why, "tools": ", ".join(used), "answer": text.replace("\n", " ")[:400]})
    print(("PASS " if ok else "FAIL ") + c["id"], "|", why)


def judge(kind, text, used, expect, tools, ctx):
    text = re.sub(r"(?<=\d)[\u202f\u2009\u00a0](?=\d{3}(?!\d))", "", text)   # "2 033" -> "2033"
    text = text.replace("\u2019", "'").replace("\u2011", "-").replace("\u202f", " ").replace("\u2009", " ")
    if tools and not all(t in used for t in tools):
        return False, f"expected tools {tools}, used {used}"
    if kind == "number":
        missing = [e for e in expect if not has_number(text, float(e))]
        return (not missing), ("all numbers found" if not missing else f"missing {missing}")
    if kind == "insufficient":
        return bool(INSUFFICIENT.search(text)), "acknowledged missing data" if INSUFFICIENT.search(text) else "did not say data is insufficient"
    if kind == "number_any":
        ok = any(has_number(text, float(e)) for e in expect)
        return ok, "matches the planner output" if ok else f"none of {expect} found"
    if kind == "contains":
        miss = [w for w in expect if w.lower() not in text.lower()]
        return (not miss), "ok" if not miss else f"missing words {miss}"
    if kind == "tool":
        claimed_saved = re.search(r"\b(created|saved|added)\b(?!.*confirm)", text, re.I) and not ctx.pending
        if not ctx.pending:
            return False, "no proposal made"
        a = ctx.pending[-1]["args"]
        owners = dict(zip(ctx.D.campaigns["campaign_id"], ctx.D.campaigns["owner_name"]))
        if a.get("campaign_id") in owners and a.get("owner_name") != owners[a["campaign_id"]]:
            return False, f"owner {a.get('owner_name')} is not the campaign owner {owners[a['campaign_id']]}"
        return not claimed_saved, "proposal pending, owner correct"
    return False, "unknown kind"


def main():
    if not os.getenv("GROQ_API_KEY"):
        sys.exit("Set GROQ_API_KEY in .env first.")
    db.reset_to_original()
    D = M.load_data()
    results = []
    for c in build_cases(D):
        try:
            run_case(c, D, results)
        except Exception as e:  # noqa: BLE001
            results.append({"id": c["id"], "question": c["q"], "pass": False, "why": f"error {e}", "tools": "", "answer": ""})
            print("ERROR", c["id"], e)
        time.sleep(float(os.getenv("EVAL_SLEEP", "8")))  # stay under free-tier token-per-minute limits

    # changed data: add ₹50,000 to Paid Social and ask again
    daily = db.read_table("src_daily")
    extra = daily[daily["campaign_id"] == "C02"].iloc[[0]].copy()
    extra["activity_id"], extra["marketing_spend_inr"] = "EVAL-EXTRA", 50000
    db.write_table(pd.concat([daily, extra]), "src_daily")
    D2 = M.load_data()
    new_spend = M.campaign_table(D2, FINAL).set_index("campaign_name").loc["Paid Social", "spend_inr"]
    new_cpv = M.campaign_table(D2, FINAL).set_index("campaign_name").loc["Paid Social", "cost_per_visitor"]
    run_case(case("changed-data", "What is Paid Social's total spend and cost per visitor now?", "number", [new_spend, new_cpv]), D2, results)

    passed = sum(r["pass"] for r in results)
    lines = [f"# Copilot evaluation\n", f"Model: `{C.DEFAULT_MODEL}` · {time.strftime('%Y-%m-%d %H:%M')} · **{passed}/{len(results)} passed**\n",
             "| # | Case | Question | Result | Why | Tools used |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(results, 1):
        lines.append(f"| {i} | {r['id']} | {r['question']} | {'✅' if r['pass'] else '❌'} | {r['why']} | {r['tools']} |")
    lines.append("\n## Answers\n")
    for r in results:
        lines.append(f"**{r['id']}**: {r['answer']}\n")
    (ROOT / "eval" / "results.md").write_text("\n".join(lines))
    print(f"\n{passed}/{len(results)} passed → eval/results.md")


if __name__ == "__main__":
    main()
