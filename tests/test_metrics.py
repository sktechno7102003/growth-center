"""Deterministic checks of the metric engine (no LLM). Run:  .venv/bin/python tests/test_metrics.py

Uses a temporary SQLite database so the app's own data is never touched.
"""
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{tmp}/test.db"

from core import db, metrics as M, model as G, copilot as C  # noqa: E402

db.reset_to_original()
D = M.load_data()
FINAL, PRE = date(2025, 4, 20), date(2025, 3, 1)
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


h = M.headline(D, FINAL)
check("visitors = 2,050 distinct external verified", h["visitors"] == 2050, h["visitors"])
check("registered = 2,800 distinct external people", h["registered"] == 2800, h["registered"])
check("confirmed (latest status) = 2,500", h["confirmed"] == 2500, h["confirmed"])
check("identified external people = 3,625", h["identified_people"] == 3625, h["identified_people"])
check("walk-ins = 125", h["walk_ins"] == 125, h["walk_ins"])
check("spend = 274,000 INR net of credits", h["spend_inr"] == 274000, h["spend_inr"])
check("revised targets apply after 15 Mar", h["visitor_goal"] == 2200 and h["budget_inr"] == 300000)
check("duplicates removed: 2 / 4 / 20", D.quality["Daily Marketing"]["duplicates_removed"] == 2
      and D.quality["Registration History"]["duplicates_removed"] == 4 and D.quality["Check-ins"]["duplicates_removed"] == 20)

p = M.headline(D, PRE)
check("no leakage: 0 visitors before the event", p["visitors"] == 0, p["visitors"])
check("launch targets apply on 1 Mar", p["visitor_goal"] == 1800 and p["budget_inr"] == 240000)
check("show-up unknown before the event", p["show_up_rate"] is None)

g = M.gap_decomposition(D, FINAL)
check("gap decomposition adds up", g["visitor_goal"] + g["registration_effect"] + g["show_up_effect"] + g["walk_in_effect"] == g["visitors"], g)

t = M.campaign_table(D, FINAL).set_index("campaign_name")
check("Paid Social cost per visitor ~274", round(t.loc["Paid Social", "cost_per_visitor"]) == 274)
check("Paid Social and Creators flagged Stop / cut", t.loc["Paid Social", "flag"] == "Stop / cut" and t.loc["Creator Partners", "flag"] == "Stop / cut")
check("campaign visitors + walk-ins = total", t["visitors"].sum() + h["walk_ins"] == h["visitors"])

s = G.plan_summary(D, 300000, True)
r = s["range"]
check("planner range ordered P10 < P50 < P90", r["p10"] < r["p50"] < r["p90"], (r["p10"], r["p50"], r["p90"]))
check("planner spends the budget", abs(s["optimised"]["spend"] - 300000) <= G.STEP_INR)
check("re-allocation beats 2025 mix", s["optimised"]["total_visitors"] > s["same_mix"]["total_visitors"])

check("calculator handles commas and round()", C.safe_calc("round(93000/340,1)") == 273.5 and C.safe_calc("1,000*2") == 2000)

# changed data flows through
daily = db.read_table("src_daily")
extra = daily.iloc[[0]].copy()
extra["activity_id"] = "TEST-ROW"
extra["campaign_id"], extra["campaign_name"] = "C02", "Paid Social"
extra["marketing_spend_inr"] = 50000
db.write_table(__import__("pandas").concat([daily, extra]), "src_daily")
D2 = M.load_data()
check("edited spend updates totals (+50,000)", M.headline(D2, FINAL)["spend_inr"] == 324000)
check("copilot tool sees edited data", C.run_tool("get_overview", {}, C.Ctx(D2, FINAL))["headline"]["spend_inr"] == 324000)

width = max(len(n) for n, _, _ in results)
for n, ok, d in results:
    print(f"{'PASS' if ok else 'FAIL'}  {n.ljust(width)}  {'' if ok else d}")
failed = [n for n, ok, _ in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
