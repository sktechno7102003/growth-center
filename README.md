<div align="center">

# 🎪 CampusFest Growth Center

### Challenge A: Attendee Growth · RISA Labs Growth APM Assignment · **Suman Kumar**

[![Live app](https://img.shields.io/badge/▶_Live_app-growth--center--risa--labs.streamlit.app-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://growth-center-risa-labs.streamlit.app/)
[![Slides](https://img.shields.io/badge/3--slide_strategy-PDF-4F46E5?style=for-the-badge)](https://github.com/sktechno7102003/growth-center/blob/main/slides/CampusFest_Attendee_Growth_Suman_Kumar.pdf)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.67-FF4B4B?logo=streamlit&logoColor=white)
![Groq](https://img.shields.io/badge/AI-Groq_gpt--oss--120b-F55036)
![Tests](https://img.shields.io/badge/metric_tests-21%2F21_passing-10B981)
![Eval](https://img.shields.io/badge/copilot_eval-17%2F18-10B981)

**Code:** [github.com/sktechno7102003/growth-center](https://github.com/sktechno7102003/growth-center)

**A growth strategy and the working command center to run it: a dashboard, a campaign and task manager, and an AI copilot that answers from live data.**

</div>

<p align="center"><img src="https://raw.githubusercontent.com/sktechno7102003/growth-center/main/slides/charts/app_overview.jpg" width="820" alt="Growth Center Command Center: KPI cards vs goals, people funnel and gap-to-goal waterfall"></p>

---

## ⚡ The answer in 30 seconds

> **2025 reached 2,050 verified visitors against a 2,200 goal.** The whole gap came from **registration volume** (2,800 vs a 3,200 goal); show-up matched plan at 68.75%. The money was in the wrong places: **Paid Social and Creators took 56% of spend but brought 25% of visitors**, at ₹274 and ₹337 per visitor with only 50% showing up.
>
> **Plan:** on the same ₹3L, move money to peer channels where people actually show up, and add a show-up programme.
> **Base case 2,860 visitors (+40%) · Stretch 3,120 (P90) · Downside 2,650 (P10).**

| 2025 actual | 2026 base | 2026 stretch | Cost per visitor | Budget |
|:---:|:---:|:---:|:---:|:---:|
| **2,050** | **2,860** (+40%) | **3,120** (+52%) | ₹134 → **₹105** | ₹3L (unchanged) |

---

## 🧪 Reviewer quick test (3 minutes)

Open the **[live app](https://growth-center-risa-labs.streamlit.app/)** (the first load can take ~30 s while the free server wakes up), then try:

| # | Do this | What you should see |
|---|---|---|
| 1 | **Command Center** → read the waterfall | Why we missed the goal: −275 from registrations, 0 from show-up, +125 walk-ins |
| 2 | Sidebar → click **1 Mar** | The whole app replays that day: visitors become projections, the March target plan applies, nothing from later leaks in |
| 3 | **Budget Planner** → set budget to **200000** | Instant re-plan: new allocation, P10/P50/P90 range, response curves |
| 4 | **Data & Quality** → edit a Paid Social spend row → **Save** | Every page and the copilot recalculate from the edited data |
| 5 | **AI Copilot** → *"Which campaign should we cut and where should the money go?"* → follow up *"And its show-up rate?"* | A grounded answer; open **🔎 How this was calculated** to see every tool call |
| 6 | **AI Copilot** → *"How many visitors were female?"* | *"The data cannot answer this"*, plus what data would be needed |
| 7 | **AI Copilot** → *"Create a task for the weakest campaign's owner"* → **Confirm** | The task appears on **Tasks & Decisions** with owner, due date and KPI |

---

## 📊 Slide 1: How high can we aim?

<table><tr>
<td width="56%"><img src="https://raw.githubusercontent.com/sktechno7102003/growth-center/main/slides/charts/s1_bridge.png" alt="Bridge from 2,050 to 2,860 visitors"></td>
<td width="44%"><img src="https://raw.githubusercontent.com/sktechno7102003/growth-center/main/slides/charts/s1_funnel.png" alt="Funnel 2025 vs 2026 plan"></td>
</tr><tr>
<td><b>Bridge:</b> +108 from ₹26k more budget, <b>+579 from re-allocating channels</b>, +123 from the show-up programme</td>
<td><b>Funnel:</b> 4,340 identified → 3,350 registered → 2,860 visitors; show-up 69% → 82%</td>
</tr></table>

**City: Delhi NCR.** The densest metro-linked college cluster in India (DU, IP University, NCR campuses). Short, cheap travel lifts show-up, which is our biggest lever. *Assumption: the 2025 data reflects this city.*

**Capacity check:** the 2025 peak hour held 12% of visitors. At the base case that is ~350 admissions/hour vs an assumed 1,800/hour gate capacity ✔.

## 🎯 Slide 2: Where will we place our bets?

<table><tr>
<td width="52%"><img src="https://raw.githubusercontent.com/sktechno7102003/growth-center/main/slides/charts/s2_matrix.png" alt="Impact vs cost of each bet"></td>
<td width="48%"><img src="https://raw.githubusercontent.com/sktechno7102003/growth-center/main/slides/charts/s2_shift.png" alt="Budget shift vs 2025"></td>
</tr></table>

Ranked by **ICE** (Impact, Confidence, Ease; 1–10), ties broken by ₹ per incremental visitor:

| # | Bet | +Visitors | Δ Budget | ₹ / extra visitor | ICE |
|:---:|---|:---:|:---:|:---:|:---:|
| 🟥 1 | **Fund the peers:** Paid Social → retargeting only, Creators → 0 | −274 | **frees ₹108k** | – | **8.0** |
| 🟩 2 | **College club group passes** (86% show-up in 2025) | **+377** | +₹46k | ₹122 | 7.7 |
| 🟦 3 | **Show-up programme:** WhatsApp reminders + QR, 10% holdout | +201 | +₹15k | **₹75** | 7.3 |
| 🟦 4 | **Referral loop** (cheapest 2025 channel, ₹69/visitor) | +243 | +₹28k | ₹115 | 7.3 |
| 🟪 5 | **Ambassadors paid per verified check-in** | +233 | +₹40k | ₹172 | 6.3 |

**Rejected:**
- Broad paid prospecting: ₹ per registration doubled by March.
- Creator flat fees: only 50% show-up.
- Celebrity headliner: no data, high fixed cost, gate risk.
- More email blasts: 229 opt-outs, 51% from Paid Social.

## 🚦 Slide 3: How will we know what's working?

<table><tr>
<td width="55%"><img src="https://raw.githubusercontent.com/sktechno7102003/growth-center/main/slides/charts/s3_fatigue.png" alt="Back-test of the stop rule on Paid Social"></td>
<td width="45%">

**Back-test:** the same stop rule the dashboard uses would have flagged Paid Social on **1 Mar 2025**, six weeks before the event.

Every bet has a **leading signal** and a **scale / change / stop** line, reviewed weekly. Checkpoints:
- **T−8 weeks:** paid and referrals
- **T−4 weeks:** re-plan the budget
- **T−2 weeks:** reminders start, with a holdout
- **T+1 week:** holdout readout and retro

</td>
</tr></table>

| Bet | Early signal | ✅ Scale if | 🟠 Change if | 🛑 Stop if |
|---|---|---|---|---|
| 1 Fund the peers | Retargeting ₹ per registration | ≤ ₹100 | ₹100–147 | > ₹147 for 2 weeks |
| 2 Club passes | Regs per club by T−8w | ≥ 25 | 10–25 | < 10, or > ₹150 per confirmed |
| 3 Show-up | Uplift vs 10% holdout | ≥ 5 pp | 2–5 pp | < 2 pp |
| 4 Referrals | Referred regs per registrant | ≥ 0.15 | 0.05–0.15 | < 0.05 after 2 weeks |
| 5 Ambassadors | Check-ins per ambassador | ≤ ₹110 per confirmed | ₹110–160 | > ₹160, or > 5% unverified |

---

## 🏗️ How the product works

```mermaid
flowchart LR
    A[📥 Excel source pack] --> B[🧹 Clean layer<br/>dedupe · external only · as-of cutoff]
    B --> C[(📐 Metric engine<br/>single source of truth)]
    C --> D[🎯 Dashboard pages]
    C --> E[🧮 Budget Planner<br/>diminishing returns + Monte Carlo]
    C --> F[🤖 AI Copilot<br/>16 tools · traced]
    F -- calls --> E
    D -- create task --> G[✅ Tasks + decision log]
    F -- propose → user confirms --> G
    G -- KPI before vs after --> C
```

Dashboard, planner and copilot all read the **same metric engine**, so their numbers can never disagree.

### The insight → action workflow

```mermaid
sequenceDiagram
    actor PM as Growth PM
    participant CC as Command Center
    participant AI as AI Copilot
    participant T as Tasks
    CC->>PM: 🚦 Paid Social flagged "Stop / cut" (₹274 per visitor, 192% of blended)
    PM->>AI: Why, and where should the money go?
    AI->>AI: get_campaign_metrics → run_budget_plan → calculate
    AI-->>PM: Cut to retargeting; move ₹ to clubs and referrals (numbers + trace)
    PM->>AI: Create a task for the owner
    AI-->>PM: Proposed task (owner, due date, KPI) [Confirm / Cancel]
    PM->>T: ✅ Confirm → saved
    T-->>CC: KPI tracked: 14 days before vs after
```

| Page | Assignment requirement | What it does |
|---|---|---|
| 🎯 **Command Center** | Measure | KPIs vs targets, people funnel, gap-to-goal waterfall, pacing and projection, spend vs budget, "needs attention" list with one-click tasks |
| 📣 **Campaigns** | Measure, diagnose, decide | Scale / Keep / Change / Stop flag and reason per campaign, spend share vs outcome share, efficiency matrix, drill-down, editable plan (changes auto-logged) |
| 🔍 **Diagnostics** | Diagnose | Stage-conversion heatmap and bottleneck, weekly trends, "what changed between two dates", cohort show-up, engagement and opt-outs |
| 🧮 **Budget Planner** | Decide | Re-plan for any budget or excluded channel: allocation, P10/P50/P90, response curves, tornado sensitivity, gate check |
| ✅ **Tasks & Decisions** | Manage execution | Kanban board, editable tasks (owner, due date, status, KPI), action → result view, decision log |
| 🤖 **AI Copilot** | Brownie points | Grounded tool-calling chat, calculation trace, confirm-before-save actions, follow-ups, says so when the data cannot answer |
| 🗂️ **Data & Quality** | Changed-data testing | Cleaning report, known data gaps, inline edit, upload or reset the workbook, download |

**Snapshot date:** a sidebar date drives every page and the copilot. Nothing after it is counted, so you can replay the campaign as it looked on any day.

**Action → result:** each task's KPI is compared over the 14 days before its baseline vs from the baseline to the selected date. Counts are per day and costs are period costs, so growing totals cannot fake an improvement.

### 🤖 Why the copilot can be trusted

| Principle | How it is built |
|---|---|
| **Grounded** | Groq LLM with tool calling over **16 tools** that call the same metric engine. No data is pasted into the prompt. `query_records` handles unfamiliar questions |
| **Reliable maths** | A `calculate` tool (safe AST evaluator) produces every derived number |
| **Traceable** | 🔎 *How this was calculated* lists every tool call, its arguments and its result |
| **Acts only with consent** | `propose_*` tools only propose. Nothing is saved until you click **Confirm**. Unknown owners or campaigns are rejected |
| **Honest about gaps** | Known gaps (no demographics, revenue or college) live in a tool. Before the event it says nobody has attended yet |
| **Follow-ups** | Conversation context is kept. Old raw tool output is pruned to stay inside free-tier token limits |

---

## 🧾 Sourced facts vs assumptions

| Item | Value | Type | Basis |
|---|---|---|---|
| Verified unique visitors 2025 | 2,050 (incl. 125 walk-ins) | 🟢 Fact | External, admitted + verified check-ins, distinct `person_id`, deduplicated |
| Registrations / confirmed | 2,800 / 2,500 | 🟢 Fact | Latest status per registration ≤ cutoff |
| Spend | ₹2,74,000 net (4 vendor credits) | 🟢 Fact | Deduplicated by `activity_id` |
| Targets | Launch: 1,800 visitors / ₹2.4L · Revised (15 Mar): 2,200 / ₹3L | 🟢 Fact | Latest target version ≤ date |
| ₹/visitor and show-up per channel | e.g. Referrals ₹69 / 79%, Paid Social ₹274 / 50% | 🟢 Fact | Recorded acquisition source |
| Paid Social fatigue | ₹/reg ₹110 (1st half) → ₹200 (2nd half) | 🟢 Fact | Weekly spend ÷ registrations |
| Peak gate load | 251 first admissions in the peak hour (12%) | 🟢 Fact | Check-in timestamps |
| Delhi NCR = 2025 city | – | 🟠 Assumption | The dataset names no city |
| Diminishing returns β | 0.35–0.75 per channel | 🟠 Assumption (Paid Social has evidence) | `core/model.py` |
| Spend cap / low-spend efficiency cap | 2.5× / 1.5× 2025 | 🟠 Assumption | No evidence beyond the observed range |
| Reminder programme | ₹15k, +2 / 6 / 10 pp show-up | 🟠 Assumption | Proven with a 10% holdout |
| Demand noise, walk-ins | ±10%; 80–200 walk-ins | 🟠 Assumption | Same city and festival |
| Venue / gates | 5,000 unique; 6 gates × 300 scans/hour | 🟠 Assumption | Editable in the planner |

## 🧮 Detailed calculations

**Gap to goal (Command Center waterfall)**
```
planned show-up     = visitor goal / registration goal = 2,200 / 3,200 = 68.75%
registration effect = (2,800 − 3,200) × 68.75%                       = −275
show-up effect      = 1,925 registered visitors − 2,800 × 68.75%      =    0
walk-ins                                                             = +125
visitors            = 2,200 − 275 + 0 + 125                          = 2,050 ✔
```

**Response curve (Budget Planner)**, for each channel *c*:
```
visitors_c(S) = min( V0_c × (S / S0_c)^β_c ,  S × 1.5 × V0_c / S0_c ),   0 ≤ S ≤ 2.5 × S0_c
```
S0 and V0 are recomputed live from the data. A greedy optimiser hands out the budget in ₹1,000 steps, each to the channel with the highest marginal visitors. The range comes from 2,000 Monte Carlo runs varying β (±0.15), demand (±10%), reminder uplift (2–10 pp) and walk-ins (80–200).

**Plan allocation at ₹3L**

| Channel | 2025 | 2026 plan | Plan visitors |
|---|---:|---:|---:|
| College Partnerships | ₹31k | ₹77k | 762 |
| Campus Ambassadors | ₹42k | ₹82k | 623 |
| Student Referrals | ₹19k | ₹47k | 518 |
| Paid Social (retargeting) | ₹93k | ₹44k | 241 |
| Community Groups | ₹16k | ₹23k | 205 |
| Organic Search | ₹14k | ₹12k | 185 |
| Creator Partners | ₹59k | ₹0 | 0 |
| Show-up programme | – | ₹15k | +201 |
| Walk-ins | – | – | +125 |
| **Total** | **₹274k** | **₹300k** | **2,860** |

---

## ✅ Testing

| Suite | Result | What it covers |
|---|---|---|
| `tests/test_metrics.py` | **21 / 21 pass** | Headline numbers; duplicates removed (2 / 4 / 20); no future leakage; target version by date; gap adds up; flags; planner consistency; calculator; edited data reaching the dashboard and the copilot |
| `eval/run_eval.py` (live Groq) | **17 / 18 pass** ([results](https://github.com/sktechno7102003/growth-center/blob/main/eval/results.md)) | Numbers and %, comparisons, follow-ups, as-of dates, pre-event attendance, unfamiliar questions, data gaps (gender, revenue, college), budget re-plan, task proposals, changed data |
| Manual | ✔ | Every page on two snapshot dates, locally and on the deployed app |

Notes on the eval:
- Expected answers are computed live, so the eval stays valid when the data changes.
- The one marked failure actually answered correctly (*"0 people – the event hasn't started yet"*), but the checker missed the curly apostrophe. The checker has since been fixed.
- Earlier runs caught three real issues, all fixed:
  - Confirmed registrations were called attendees before the event.
  - A task was given to an owner who does not exist.
  - A planner number was guessed instead of computed.

## 🚀 Setup

```bash
cd growth-center
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env              # add GROQ_API_KEY (free: https://console.groq.com/keys)
.venv/bin/streamlit run app.py
```

- The first run imports `data/attendee_dataset_original.xlsx` (the untouched source pack) into SQLite.
- **Deployed on** Streamlit Community Cloud, with the key in Secrets.
- For durable storage, set `DATABASE_URL` to a hosted Postgres such as Supabase.
- Tests: `.venv/bin/python tests/test_metrics.py`
- Copilot eval: `.venv/bin/python eval/run_eval.py`
- Slide charts: `.venv/bin/python slides/make_charts.py`

## 🧰 Tools used

| Tool | Plan | Use |
|---|---|---|
| Python 3.12, Streamlit 1.67, Plotly, pandas, SQLAlchemy | free / OSS | App, charts, storage |
| Groq API (`openai/gpt-oss-120b`, falls back to `openai/gpt-oss-20b`) | free tier | Copilot |
| matplotlib | OSS | Slide charts |
| Streamlit Community Cloud | free | Hosting |
| Claude (Claude Code) | – | Pair-programming, analysis and drafting. Every number was re-computed from the data and checked by the tests above |

No templates were reused. All code was written for this assignment.

## ⚠️ Known limitations

- **One season of data.** The β values are judgement backed by limited evidence, so planner outputs are estimates, which is why ranges are shown. Weekly spend is posted in lumps, so the slides use a 2-week rolling view.
- **Single-touch attribution.** Channel overlap (for example ambassadors and clubs on the same campus) is not measured.
- **Missing operational data.** Venue capacity and gate throughput are assumptions. There are no demographics or revenue, so the copilot declines those questions.
- **Action → result is before/after, not causal.** The show-up bet uses a holdout for causality.
- **Hosting.** The free Streamlit Cloud app can sleep, and its SQLite storage resets on a restart. There are no user accounts.
- **Copilot speed.** The free Groq tier allows 8k tokens a minute, so a burst of questions can wait 30–60 s. The client switches model or waits automatically.

## 💡 Why this matters for RISA

A registration that never turns into a visit is the same problem as a **therapy order that never turns into a treatment start**. The same playbook applies:
- Measure the real outcome, not the vanity metric.
- Find the stage where people drop out.
- Put money where conversion actually happens.
- Act on a leading indicator with pre-agreed stop lines.
