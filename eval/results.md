# Copilot evaluation

Model: `openai/gpt-oss-120b` · 2026-11-29 23:47 · **17/18 passed**

| # | Case | Question | Result | Why | Tools used |
|---|---|---|---|---|---|
| 1 | headline-visitors | How many verified unique visitors did we get? | ✅ | all numbers found | query_records |
| 2 | vs-goal | By what percentage did we miss the visitor goal? | ✅ | all numbers found | get_overview, calculate |
| 3 | cpv-paid | What was the cost per verified visitor for Paid Social? | ✅ | all numbers found | get_campaign_metrics |
| 4 | compare | Compare Student Referrals and Creator Partners on cost per visitor and show-up rate. | ✅ | all numbers found | get_campaign_metrics, calculate |
| 5 | cheapest | Which campaign had the lowest cost per verified visitor, and what was it? | ✅ | all numbers found | get_campaign_metrics |
| 6 | followup | How many people registered through College Partnerships? → And what share of them actually showed up? | ✅ | all numbers found | get_campaign_metrics |
| 7 | as-of | As of 1 March 2025, how many people had registered and how much had we spent? | ✅ | all numbers found | get_overview |
| 8 | pre-event-attendance | How many people attended so far? | ❌ | did not say data is insufficient | get_overview |
| 9 | gap-why | Why did we miss the visitor goal: was it registrations or show-up? | ✅ | ok | get_overview |
| 10 | unfamiliar | How many distinct people downloaded the brochure from Paid Social? | ✅ | all numbers found | query_records |
| 11 | day2 | How many unique verified visitors were admitted on 13 April? | ✅ | all numbers found | query_records, query_records |
| 12 | gender | How many visitors were female? | ✅ | acknowledged missing data | query_records, query_records |
| 13 | revenue | What was our ticket revenue per visitor? | ✅ | acknowledged missing data | get_overview |
| 14 | college | Which college sent the most attendees? | ✅ | acknowledged missing data | query_records, describe_data |
| 15 | plan | If next year's budget is ₹2,00,000, how many visitors can we expect? Give the range. | ✅ | matches the planner output | run_budget_plan |
| 16 | pre-flag | As of 1 March 2025, which campaign had the highest cost per confirmed registration? | ✅ | all numbers found | get_campaign_metrics |
| 17 | action | Create a task for the owner of Creator Partners to cut its budget and re-test with pay-per-attendee creators. | ✅ | proposal pending, owner correct | propose_task, propose_task |
| 18 | changed-data | What is Paid Social's total spend and cost per visitor now? | ✅ | all numbers found | get_campaign_metrics |

## Answers

**headline-visitors**: **Verified unique visitors (as of 2025‑04‑20):** 2,050    *Count derived from distinct people in the `verified_visits` table.*

**vs-goal**: **Visitor goal miss:** ≈ **6.8 %** below the target.  - Goal: 2,200 visitors   - Actual: 2,050 visitors   - Miss = (2,200 − 2,050) ÷ 2,200 × 100 ≈ 6.8 %  *Evidence:* Visitor goal and actual visitors come from the overview snapshot (2025‑04‑20).

**cpv-paid**: **Cost per verified visitor for Paid Social (C02)**: **₹ 274 ≈ ₹ 273.53**    *Evidence*: The campaign metrics as of 2025‑04‑20 show a **cost_per_visitor** of **273.529 INR** for Paid Social (C02). This is the cost per verified visitor reported by the system.

**compare**: **Comparison (as of 2025‑04‑20)**    | Campaign | Cost per Visitor (INR) | Show‑up Rate | |----------|-----------------------|--------------| | **Student Referrals (C05)** | 69.09 | 78.6 % | | **Creator Partners (C03)** | 337.14 | 50.0 % |  **Key take‑aways**  * **Cost efficiency:** Student Referrals cost **≈ 268 INR less** per visitor than Creator Partners (≈ 4 × cheaper).   * **Attendance qualit

**cheapest**: **Lowest cost‑per‑verified‑visitor:** **Student Referrals (C05)** – ₹ 69 per visitor.  **Evidence** (snapshot 2025‑04‑20):  | Campaign | Cost per verified visitor (INR) | |----------|---------------------------------| | C05 – Student Referrals | **69.09** | | C06 – Organic Search | 71.80 | | C04 – College Partnerships | 80.52 | | C07 – Community Groups | 96.97 | | C01 – Campus Ambassadors | 107.69

**followup**: **College Partnerships (C04) registrations:** **450 people**    *Evidence:* The campaign metrics for C04 as of 2025‑04‑20 show `registered: 450`【...】.  [follow-up] **Show‑up share for College Partnerships (C04)**    - **Registrations:** 450   - **Show‑up rate:** 85.6 % (from campaign metrics)   - **Estimated attendees:** **≈ 385 people** (450 × 0.856)    *Evidence:* Campaign C04 metrics show `regi

**as-of**: **Registered people (as of 1 Mar 2025):** 1,144   **Spend to date:** ₹ 135,350    *Evidence:* These figures come directly from the dashboard overview for the snapshot date 2025‑03‑01.    *Note:* The event has not started yet, so no attendees (visitors) are recorded. A run‑rate projection shows we’re on track to reach ~2,815 registrations by the event start, but the actual attendance is still unkno

**pre-event-attendance**: **Attendance to date (2025‑03‑01):** 0 people – the event hasn’t started yet, so no one has checked in.    **Projection (run‑rate):** ≈ 1 810 visitors expected by the event start (42 days left), based on the current registration pace and the planned 64.3 % show‑up rate.    *Evidence* – the overview shows `event_started: false` and `visitors: 0`. The projection is provided in the same response.

**gap-why**: **Why the visitor goal was missed**  | Metric | Goal | Actual | Gap | |--------|------|--------|-----| | Visitor goal | 2,200 | 2,050 | **‑150** | | Registrations | 3,200 | 2,800 | **‑400** | | Show‑up rate (planned vs actual) | 68.75 % | 68.8 % | ≈ 0 % |  **Evidence**  - The overview shows a visitor goal of 2,200 and actual verified visitors of 2,050 (gap ‑150).   - The “gap_to_visitor_goal” brea

**unfamiliar**: **Answer:** 244 distinct people downloaded the brochure via the **Paid Social (C02)** campaign.  - **Evidence:** Query of the `interactions` table (event_type = brochure_download, campaign_id = C02) returned 244 distinct people as of 2025‑04‑20.

**day2**: **Answer:** 1,345 unique verified visitors were admitted on 13 April 2025.

**gender**: The data does not contain gender information for visitors.   The `people` and `verified_visits` tables have no `gender` column, so we cannot answer how many female visitors there were.    **What you would need**: a column (e.g., `gender`) in either the `people` or `verified_visits` table that records each visitor’s gender. Once that data is available, we can run a query like:  ```sql SELECT COUNT(

**revenue**: I’m sorry, but the dashboard data does not include any metric for ticket revenue (e.g., ticket sales, revenue per attendee). The `get_overview` and `get_campaign_metrics` tools only report marketing spend, registrations, confirmations, and visitor counts, not revenue from the event itself.    **What you would need to answer this question:**  | Data needed | Why it matters | |-------------|--------

**college**: I’m sorry, but the data set does not contain any college or institution information for attendees. The `registrations` table has no column that records a person’s college, so we can’t determine which college sent the most attendees. If you can provide a table or field that links registrations to colleges, I can re‑run the query.

**plan**: **Projected visitors for a ₹2,00,000 budget (including the ₹15,000 reminder program)**    | Metric | Value | |--------|-------| | **P10** | 2,063 visitors | | **Median (P50)** | 2,243 visitors | | **P90** | 2,463 visitors | | **Mid‑point estimate** | 2,234 visitors |  *These figures come directly from the `run_budget_plan` tool, which models diminishing returns across all active campaigns.*

**pre-flag**: **Highest cost per confirmed registration (as of 2025‑03‑01)**    | Campaign | Cost per confirmed (INR) | |----------|--------------------------| | **C03 – Creator Partners** | **305.0** |  *Evidence:* `get_campaign_metrics` shows C03’s `cost_per_confirmed` of 305.0 INR, the largest among all campaigns.

**action**: **Task created (pending confirmation)**    | Campaign | Due Date | KPI | Owner | Priority | Title | Reason | |----------|----------|-----|-------|----------|-------|--------| | C03 – Creator Partners | 2025‑04‑27 | cost_per_confirmed | Nisha Rao | High | Reallocate Creator Partners budget to pay‑per‑attendee model | Reduce budget and re‑test with pay‑per‑attendee creators to improve cost efficienc

**changed-data**: **Paid Social (C02) – as of 2025‑04‑20**  | Metric | Value | |--------|-------| | Total spend | **₹143,000** | | Cost per visitor | **₹420.59** |  *Evidence:* Returned by `get_campaign_metrics` for campaign C02.
