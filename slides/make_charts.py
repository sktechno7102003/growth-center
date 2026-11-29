"""Builds the PNG charts used in the 3-slide strategy deck from the live model numbers.

Run: .venv/bin/python slides/make_charts.py   (writes slides/charts/*.png)
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import metrics as M  # noqa: E402

OUT = ROOT / "slides" / "charts"
OUT.mkdir(exist_ok=True)
N = json.loads((ROOT / "slides" / "model_numbers.json").read_text())

INK, SOFT, GRID = "#14213D", "#4A5568", "#E6E8F0"
BG = "#FBFBF8"
IND, PINK, GREEN, RED, AMBER, SKY, VIO = "#4F46E5", "#EC4899", "#10B981", "#EF4444", "#F59E0B", "#0EA5E9", "#8B5CF6"
CC = {"Paid Social": "#F43F5E", "Creator Partners": "#F59E0B", "Campus Ambassadors": "#8B5CF6",
      "College Partnerships": "#10B981", "Student Referrals": "#0EA5E9", "Community Groups": "#EC4899", "Organic Search": "#14B8A6"}

plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 18, "axes.edgecolor": GRID,
                     "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": "white", "axes.facecolor": "white"})


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


# ------------------------------------------------------------------ 1. bridge 2025 -> base, with range
def bridge():
    a, same, optn, opt = N["actual_2025"], N["same_mix"], N["opt_no_rem"], N["opt"]
    steps = [("2025\nactual", a, "abs"), ("+₹26k\nbudget", same - a, "rel"), ("Re-allocate\nchannels", optn - same, "rel"),
             ("Show-up\nlever", opt - optn, "rel"), ("2026\nbase", opt, "abs")]
    fig, ax = plt.subplots(figsize=(10.4, 5.6))
    run = 0
    for i, (lbl, v, kind) in enumerate(steps):
        if kind == "abs":
            col = INK if i == 0 else IND
            ax.bar(i, v, color=col, width=0.62, zorder=3)
            ax.text(i, v + 60, f"{v:,.0f}", ha="center", va="bottom", fontsize=24, fontweight="bold", color=INK)
            run = v
        else:
            ax.bar(i, v, bottom=run, color=GREEN, width=0.62, zorder=3)
            ax.text(i, run + v + 60, f"+{v:,.0f}", ha="center", va="bottom", fontsize=22, fontweight="bold", color="#047857")
            ax.plot([i - 1 + 0.31, i - 0.31], [run, run], color="#94A3B8", lw=1.5, zorder=2)
            run += v
    # range whisker on base
    ax.errorbar(4.42, N["p50"], yerr=[[N["p50"] - N["p10"]], [N["p90"] - N["p50"]]], fmt="o", color=PINK, ms=9,
                capsize=10, lw=3, zorder=4)
    ax.text(4.62, N["p90"], f"Stretch P90\n{N['p90']:,.0f}", color=PINK, fontsize=17, fontweight="bold", va="center")
    ax.text(4.62, N["p10"], f"Downside P10\n{N['p10']:,.0f}", color=SOFT, fontsize=16, va="center")
    ax.set_xticks(range(len(steps)), [s[0] for s in steps], fontsize=17, color=INK)
    ax.set_ylim(0, 3500)
    ax.set_xlim(-0.5, 5.4)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_yticks([0, 1000, 2000, 3000], ["0", "1,000", "2,000", "3,000"])
    ax.set_ylabel("Verified unique visitors", fontsize=17)
    save(fig, "s1_bridge.png")


# ------------------------------------------------------------------ 2. funnel 2025 vs 2026
def funnel():
    reg26 = N["regs_plan"]
    idn26 = reg26 / (N["reg_2025"] / N["identified_2025"])
    stages = ["Identified\npeople", "Registered", "Verified\nvisitors"]
    v25 = [N["identified_2025"], N["reg_2025"], N["actual_2025"]]
    v26 = [idn26, reg26, N["opt"]]
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    y = np.arange(3)[::-1]
    ax.barh(y + 0.2, v25, height=0.38, color="#CBD5E1", label="2025 actual", zorder=3)
    ax.barh(y - 0.2, v26, height=0.38, color=[SKY, IND, PINK], label="2026 plan (base)", zorder=3)
    for yy, a, b in zip(y, v25, v26):
        ax.text(a + 60, yy + 0.2, f"{a:,.0f}", va="center", fontsize=18, color=SOFT)
        ax.text(b + 60, yy - 0.2, f"{b:,.0f}", va="center", fontsize=19, color=INK, fontweight="bold")
    conv25 = [v25[1] / v25[0], (v25[2] - 125) / v25[1]]
    conv26 = [v26[1] / v26[0], (v26[2] - 125) / v26[1]]
    ax.text(5350, 0.5, f"show up\n{conv25[1]:.0%} → {conv26[1]:.0%}", fontsize=16, color="#047857", va="center", ha="center", fontweight="bold")
    ax.set_yticks(y, stages, fontsize=18, color=INK)
    ax.set_xlim(0, 6000)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.legend(loc="lower right", fontsize=15, frameon=False, bbox_to_anchor=(1.0, -0.12), ncol=2)
    save(fig, "s1_funnel.png")


# ------------------------------------------------------------------ 3. bet matrix
def matrix():
    bets = [  # name, incremental visitors, incremental ₹, color, label offset
        ("① Fund the peers\n(cut Paid broad + Creators)", -274, -108000, RED, (18, -62)),
        ("② College club\ngroup passes", 377, 46000, CC["College Partnerships"], (-210, -6)),
        ("③ Show-up programme", 201, 15000, IND, (18, -10)),
        ("④ Referral loop", 243, 28000, CC["Student Referrals"], (18, -24)),
        ("⑤ Ambassadors paid\nper check-in", 233, 40000, CC["Campus Ambassadors"], (18, 12)),
    ]
    fig, ax = plt.subplots(figsize=(9.6, 6.0))
    for name, v, cost, col, off in bets[1:]:
        cpi = cost / v
        ax.scatter(cpi, v, s=cost / 55, color=col, alpha=0.85, edgecolor="white", lw=2.5, zorder=3)
        ax.annotate(name, (cpi, v), xytext=off, textcoords="offset points", fontsize=17, color=INK, fontweight="bold", va="center")
    ax.axvline(134, color=SOFT, ls="--", lw=1.5)
    ax.text(136, 400, "2025 blended\n₹134 / visitor", fontsize=15, color=SOFT, va="top")
    ax.text(62, 400, "DOUBLE DOWN", fontsize=17, color="#047857", fontweight="bold")
    ax.text(150, 150, "SCALE ONLY IF\nTHRESHOLD HOLDS", fontsize=15, color="#B45309", fontweight="bold", va="top")
    ax.set_xlim(55, 215)
    ax.set_ylim(60, 430)
    ax.set_xlabel("₹ per incremental visitor (lower is better)", fontsize=17)
    ax.set_ylabel("Incremental visitors", fontsize=17)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    save(fig, "s2_matrix.png")


# ------------------------------------------------------------------ 4. budget shift
def shift():
    al = pd.DataFrame(N["alloc"])
    al["delta"] = al["spend_plan"] - al["spend_2025"]
    al = pd.concat([al, pd.DataFrame([{"campaign_name": "Show-up programme", "delta": 15000.0}])], ignore_index=True)
    al = al.sort_values("delta")
    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    cols = [CC.get(n, IND) for n in al["campaign_name"]]
    ax.barh(al["campaign_name"], al["delta"] / 1000, color=cols, zorder=3)
    for yy, d in enumerate(al["delta"] / 1000):
        ax.text(d + (1.5 if d >= 0 else -1.5), yy, f"{d:+.0f}k", va="center", ha="left" if d >= 0 else "right",
                fontsize=18, fontweight="bold", color=INK)
    ax.axvline(0, color=INK, lw=1.2)
    ax.set_xlim(-75, 62)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", labelsize=17, colors=INK, length=0)
    ax.set_title("Budget shift vs 2025 (₹, same ₹3L total)", fontsize=18, color=SOFT, loc="left")
    save(fig, "s2_shift.png")


# ------------------------------------------------------------------ 5. leading indicator: paid social fatigue
def fatigue():
    D = M.load_data()
    w = M.weekly(D, D.history_end)
    ps = w[w["campaign_id"] == "C02"].set_index("week").sort_index()
    roll = (ps["spend_inr"].rolling(2).sum() / ps["registrations"].rolling(2).sum()).dropna()
    roll = roll[roll.index < pd.Timestamp(D.event_start) - pd.Timedelta(days=6)]
    blended = D.daily["marketing_spend_inr"].sum() / D.registrations[D.registrations["is_external"]]["person_id"].nunique()
    stop = blended * M.THRESHOLDS["stop_cost_ratio"]
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    ax.plot(roll.index, roll.values, color=CC["Paid Social"], lw=4, marker="o", ms=9, zorder=3)
    ax.axhline(stop, color=RED, ls="--", lw=2)
    first = roll[roll > stop]
    first = first[first.index > pd.Timestamp("2025-02-20")]
    if len(first):
        x0 = first.index[0]
        ax.annotate("Fatigue flag on 1 Mar:\n₹/registration 2x prior 14 days", (x0, first.iloc[0]), xytext=(25, 55),
                    textcoords="offset points", fontsize=16, color=INK, fontweight="bold",
                    arrowprops=dict(arrowstyle="->", color=INK, lw=2))
    ax.set_ylabel("₹ per registration\n(2-week rolling)", fontsize=16)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_ylim(0, max(roll.max() * 1.15, stop * 1.6))
    ax.tick_params(axis="x", labelsize=15)
    import matplotlib.dates as mdates
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.set_title(f"Paid Social 2025 · red dashed = STOP line (150% of blended, ₹{stop:,.0f})", fontsize=16, color=SOFT, loc="left")
    save(fig, "s3_fatigue.png")


for f in (bridge, funnel, matrix, shift, fatigue):
    f()
print("charts:", sorted(p.name for p in OUT.glob("*.png")))
