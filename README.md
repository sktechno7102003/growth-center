# CampusFest Growth Center — Challenge A: Attendee Growth

**Author:** Suman Kumar · RISA Labs Growth APM assignment

**What this is:** a strategy (3 slides) and a working command center for growing *actual attendance* at a college festival in **Delhi NCR**. The command center has a dashboard, a campaign and task manager, and an embedded AI copilot. Every number comes from one metric engine, so the slides, the dashboard and the copilot can never disagree.

| Deliverable | Where |
|---|---|
| 3-slide strategy (PDF) | `slides/CampusFest_Attendee_Growth_Suman_Kumar.pdf` (editable version: the Slides artifact link shared with the submission) |
| Working product | `streamlit run app.py` (setup below) |
| Copilot evaluation | `eval/run_eval.py` → `eval/results.md` |
| Metric tests | `tests/test_metrics.py` (21 checks, all passing) |

---

## 1. The answer in one paragraph

CampusFest 2025 reached **2,050 verified unique visitors** against a revised goal of 2,200, spending ₹2.74L of a ₹3L budget. The whole 150-visitor gap came from **registration volume**: 2,800 registrations vs a 3,200 goal. Show-up matched plan at 68.75%. The money was in the wrong places. **Paid Social and Creators took 56% of spend but brought 25% of visitors**, at ₹274 and ₹337 per visitor with 50% show-up. Peer channels cost ₹69–₹108 per visitor with 75–86% show-up. On the same ₹3L, moving money to peer channels and adding a show-up programme gives a **base case of 2,860 visitors (+40%)**, a **stretch of 3,120** (P90) and a downside of 2,650 (P10).

## 2. Sourced facts vs assumptions

| Item | Value | Type | Source / basis |
|---|---|---|---|
| Verified unique visitors 2025 | 2,050 (incl. 125 walk-ins) | **Fact** | Check-ins: external, admitted + verified, deduplicated by `event_id`, distinct `person_id` |
| Registrations 2025 | 2,800 distinct external people | **Fact** | Registrations ≤ cutoff, external only |
| Confirmed | 2,500 | **Fact** | Latest status per registration ≤ cutoff |
| Spend | ₹2,74,000 net (4 vendor credits) | **Fact** | Daily marketing, deduplicated by `activity_id` |
| Targets | Launch (15 Jan): 1,800 visitors / ₹2.4L · Revised (15 Mar): 2,200 / ₹3L | **Fact** | Targets sheet, latest version ≤ date |
| Channel ₹/visitor, show-up | e.g. Referrals ₹69 / 79%, Paid Social ₹274 / 50% | **Fact** | Computed per campaign (attribution = recorded acquisition source) |
| Paid Social fatigue | ₹/registration ₹110 (1st half) → ₹200 (2nd half); flagged on 1 Mar 2025 | **Fact** | Weekly spend ÷ registrations |
| Peak gate load | 251 first admissions in the busiest hour (11:00, day 1) = 12% of visitors | **Fact** | Check-in timestamps |
| Delhi NCR = same city as 2025 data | — | **Assumption** | The dataset is fictional and names no city |
| Diminishing returns β per channel | 0.35–0.75 | **Assumption** (Paid Social backed by evidence) | `core/model.py` `BETA` with a note per channel |
| Spend cap per channel | 2.5× 2025 | **Assumption** | No evidence beyond the observed range |
| Low-spend efficiency cap | ≤ 1.5× 2025 efficiency | **Assumption** | Stops the power curve from promising very cheap first rupees |
| Reminder programme | ₹15k; +2 / 6 / 10 pp show-up | **Assumption** | To be proven with a 10% holdout |
| Walk-ins | 80 / 125 / 200 | Fact (125) + range | 2025 actual |
| Year-over-year demand noise | ±10% (1 s.d.) | **Assumption** | Same city and festival |
| Venue capacity / gates | 5,000 unique; 6 gates × 300 scans/hour | **Assumption** | Not in the data; editable in the planner |

## 3. Detailed calculations

**Gap to goal (Command Center waterfall)**
```
planned show-up = visitor goal / registration goal = 2,200 / 3,200 = 68.75%
registration effect = (2,800 − 3,200) × 68.75% = −275
show-up effect      = 1,925 registered visitors − 2,800 × 68.75% = 0
walk-ins            = +125
visitors            = 2,200 − 275 + 0 + 125 = 2,050  ✔
```

**Response curve (Budget Planner)**: for each channel *c*
```
visitors_c(S) = min( V0_c × (S / S0_c)^β_c ,  S × 1.5 × V0_c / S0_c ),   0 ≤ S ≤ 2.5 × S0_c
```
S0, V0 come from 2025 data and are recomputed live, so edited data changes the plan. A greedy optimiser hands out the budget in ₹1,000 steps, each to the channel with the highest marginal visitors.

**Bridge 2,050 → 2,860 (slide 1)**

| Step | Visitors | How |
|---|---|---|
| 2025 actual | 2,050 | data |
| ₹3L at the 2025 mix | 2,158 (+108) | same shares, curves applied |
| Optimised mix, no reminders | 2,738 (+579) | greedy optimiser |
| + Show-up programme (₹15k) | 2,860 (+123) | 3,349 registrations × 6 pp − effect of the ₹15k it uses |
| Range | P10 2,651 · P50 2,873 · P90 3,124 | 2,000 Monte Carlo runs varying β (±0.15), demand (±10%), reminder uplift (2–10 pp) and walk-ins (80–200) |

**Plan allocation (₹3L):**

| Channel | 2025 | 2026 plan | Visitors |
|---|---|---|---|
| College Partnerships | ₹31k | ₹77k | 762 |
| Campus Ambassadors | ₹42k | ₹82k | 623 |
| Student Referrals | ₹19k | ₹47k | 518 |
| Paid Social (retargeting) | ₹93k | ₹44k | 241 |
| Community Groups | ₹16k | ₹23k | 205 |
| Organic Search | ₹14k | ₹12k | 185 |
| Creator Partners | ₹59k | ₹0 | 0 |
| Reminders | – | ₹15k | +201 |

Walk-ins add 125. Blended cost goes from ₹134 to ₹105 per visitor. Funnel needed: ~4,340 identified → 3,349 registered → 2,860 visitors.

**Capacity:** 12% of the P50 crowd in the peak hour ≈ 350/hour, vs 1,800/hour gate capacity ✔. P90 of 3,124 is under the 5,000 venue cap ✔.

## 4. Prioritisation framework

**ICE** (Impact, Confidence, Ease; 1–10). Ties are broken by ₹ per incremental visitor.

| # | Bet | +Visitors | Δ Budget | ₹ / extra visitor | I | C | E | ICE |
|---|---|---|---|---|---|---|---|---|
| 1 | Fund the peers: Paid Social → retargeting, Creators → 0 | −274 | −₹108k | frees money | 6 | 9 | 9 | 8.0 |
| 2 | College club group passes | +377 | +₹46k | ₹122 | 9 | 8 | 6 | 7.7 |
| 3 | Show-up programme (reminders + QR, 10% holdout) | +201 | +₹15k | ₹75 | 7 | 6 | 9 | 7.3 |
| 4 | Referral loop | +243 | +₹28k | ₹115 | 7 | 7 | 8 | 7.3 |
| 5 | Ambassadors paid per verified check-in | +233 | +₹40k | ₹172 | 7 | 6 | 6 | 6.3 |

Bet 1 is ranked first because it funds the rest. **Rejected:** broad paid prospecting, creator flat fees, a celebrity headliner, and more email blasts (229 opt-outs; 117 came from Paid Social leads). Slide 3 and the Campaigns page list the thresholds for each bet.

## 5. The product

```
Excel source ─► clean layer (dedupe, external only, as-of cutoff) ─► metric engine (core/metrics.py)
                                                                        │
                ┌───────────────────────┬───────────────────────────────┼───────────────────────┐
           Dashboard pages        Budget Planner (core/model.py)   AI Copilot (core/copilot.py)   Tasks + decision log
                └───────────── tasks / plan edits saved to DB ─────────► result feeds back into KPIs
```

| Page | Assignment requirement | What it does |
|---|---|---|
| 🎯 Command Center | Measure | KPI cards vs targets, people funnel, gap-to-goal waterfall, registration pacing and projection, spend vs budget, "needs attention" list with one-click task creation |
| 📣 Campaigns | Measure, diagnose, decide | Per-campaign KPIs with Scale / Keep / Change / Stop flags and the reason, spend share vs outcome share, efficiency matrix, drill-down, editable campaign plan (changes are auto-logged as decisions) |
| 🔍 Diagnostics | Diagnose | Stage-conversion heatmap and bottleneck per campaign, weekly trends, "what changed between two dates", cohort show-up, nurture engagement and opt-outs |
| 🧮 Budget Planner | Decide | Re-plans for any budget or excluded channel: allocation, P10/P50/P90, response curves, tornado sensitivity, gate check, assumptions table; saves to the campaign plan |
| ✅ Tasks & Decisions | Manage execution | Kanban board, editable task table (owner, due date, status, priority, campaign, KPI), action → result view, decision log |
| 🤖 AI Copilot | Brownie points | Grounded chat with tool calling, a visible calculation trace, proposals that need your confirmation, follow-up questions, and saying so when the data cannot answer |
| 🗂️ Data & Quality | Changed-data testing | Cleaning report, known data gaps, inline edit of campaign rows, upload a replacement workbook, reset, download |

A **snapshot date** (sidebar) drives every page and the copilot. Nothing after that date is counted, so you can replay the campaign as it looked on any day. Before the event, visitors are shown as projections.

**Action → result:** each task has a KPI and a baseline date. It compares the KPI over the 14 days before the baseline with the KPI from the baseline to the selected date. Counts are per day and costs are period costs, so growing cumulative totals cannot fake an improvement. Example: task #2 (club passes) moves College Partnerships from 0.6 to 10.8 registrations per day.

### AI Copilot design

- **Grounded:** LLM tool calling (Groq, OpenAI-compatible) over 16 tools that call the same metric engine (`get_overview`, `get_campaign_metrics`, `get_change_between`, `get_funnel_bottlenecks`, `run_budget_plan`, `query_records` for unfamiliar questions, …). No data is pasted into the prompt.
- **Reliable maths:** a `calculate` tool (safe AST evaluator) handles every derived number.
- **Traceable:** "How this was calculated" under each answer lists every tool call, its arguments and its result.
- **Execution with confirmation:** `propose_task`, `propose_task_update`, `propose_campaign_status` and `propose_decision` only *propose*. The UI shows Confirm / Cancel, and only Confirm writes to the database.
- **Honest about gaps:** `describe_data` lists known gaps (no demographics, revenue, college, capacity, …). The system prompt requires "the data cannot answer this" plus what data would be needed.
- **Follow-ups:** the full tool history is kept in the conversation.

## 6. Setup

```bash
cd growth-center
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env          # add GROQ_API_KEY (free: https://console.groq.com/keys)
.venv/bin/streamlit run app.py
```
- The first run imports `data/attendee_dataset_original.xlsx` (the untouched source pack) into `data/growth_center.db` (SQLite).
- To deploy with persistent storage, set `DATABASE_URL` to a hosted Postgres such as Supabase and add `psycopg2-binary` to the requirements.
- Free hosting option: Streamlit Community Cloud.
- Tests: `.venv/bin/python tests/test_metrics.py`
- Copilot eval: `.venv/bin/python eval/run_eval.py`. It uses a temporary DB, computes expected answers live, includes a changed-data case, and writes `eval/results.md`.
- Slide charts: `.venv/bin/python slides/make_charts.py`

## 7. Testing

- **Metric tests (21/21 pass):**
  - The headline numbers
  - The duplicates removed (2 / 4 / 20)
  - No future data leaking into an earlier snapshot
  - The right target version by date
  - The gap decomposition adding up
  - The flags
  - The planner's internal consistency
  - The calculator
  - Edited data flowing into both the dashboard and the copilot tools
- **Copilot eval (18 cases):**
  - Headline numbers and percentages
  - Comparisons and follow-ups
  - As-of questions
  - Pre-event attendance (must say it is unknown)
  - Unfamiliar questions (brochure downloads, day-2 visitors)
  - Data it cannot answer (gender, revenue, college)
  - Budget re-planning
  - Task proposals (must stay pending)
  - A changed-data case

  **Latest live run (Groq `openai/gpt-oss-120b`): 17/18 passed** (`eval/results.md`). The one marked failure (pre-event attendance) actually answered correctly ("0 people – the event hasn't started yet", then a labelled projection), but the checker's regex missed the curly apostrophe. The checker has been fixed since; the cases have not been re-run. Earlier runs found and fixed three real issues: confirmed registrations were called attendees before the event, a task was given to a non-existent owner, and planner numbers were guessed instead of computed.
- **Manual:** every page was clicked through at 1440 px. Charts, the editors and the replay date were checked.

## 8. Tools used

| Tool | Plan | Use |
|---|---|---|
| Python 3.12, Streamlit 1.67, Plotly, pandas, SQLAlchemy | free / OSS | App, charts, storage |
| Groq API (`openai/gpt-oss-120b`, falls back to `openai/gpt-oss-20b`) | free tier | Copilot |
| matplotlib | OSS | Slide charts |
| Claude (Claude Code) | — | Pair-programming, analysis and drafting. All numbers were re-computed from the data and checked by the tests above |

Nothing was reused from templates. All code is written for this assignment.

## 9. Known limitations

- **One season of data:** the β values are judgement backed by limited evidence, so the planner's numbers are planning estimates (that is why it shows ranges). Weekly spend is posted in lumps, so weekly cost per registration is noisy; the slides use a 2-week rolling view.
- **Attribution:** single-touch (the recorded source), so channel overlap (for example ambassadors and clubs on the same campus) is not measured.
- **Missing operational data:** venue capacity and gate throughput are assumptions. The data has no demographics or revenue, so the copilot declines those questions.
- **Action → result:** this is a before/after comparison, not causal proof; the show-up bet uses a holdout for causality.
- **Deployment:** SQLite on Streamlit Cloud resets on redeploy, so set `DATABASE_URL` for durable storage. There are no user accounts (single team view).
- **Copilot:** depends on Groq free-tier rate limits (tokens per minute); the client retries with backoff. Without a key, the rest of the app works fully.

## 10. Why this matters for RISA

A registration that never turns into a visit is the same problem as a therapy order that never turns into a treatment start. The approach here carries over directly:
- Measure the real outcome, not the vanity metric.
- Find the stage where people drop out.
- Put money where conversion actually happens.
- Watch a leading indicator with pre-agreed stop lines.
