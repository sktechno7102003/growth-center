# Copilot evaluation

Model: `openai/gpt-oss-120b` · 2026-11-30 00:26 · **18/18 passed**

| # | Case | Question | Result | Why | Tools used |
|---|---|---|---|---|---|
| 1 | headline-visitors | How many verified unique visitors did we get? | ✅ | all numbers found | query_records |
| 2 | vs-goal | By what percentage did we miss the visitor goal? | ✅ | all numbers found | get_overview, calculate |
| 3 | cpv-paid | What was the cost per verified visitor for Paid Social? | ✅ | all numbers found | get_campaign_metrics, query_records, calculate |
| 4 | compare | Compare Student Referrals and Creator Partners on cost per visitor and show-up rate. | ✅ | all numbers found | get_campaign_metrics, get_campaign_metrics |
| 5 | cheapest | Which campaign had the lowest cost per verified visitor, and what was it? | ✅ | all numbers found | get_campaign_metrics |
| 6 | followup | How many people registered through College Partnerships? → And what share of them actually showed up? | ✅ | all numbers found | get_campaign_metrics |
| 7 | as-of | As of 1 March 2025, how many people had registered and how much had we spent? | ✅ | all numbers found | get_overview |
| 8 | pre-event-attendance | How many people attended so far? | ✅ | acknowledged missing data | get_overview |
| 9 | gap-why | Why did we miss the visitor goal: was it registrations or show-up? | ✅ | ok | get_overview |
| 10 | unfamiliar | How many distinct people downloaded the brochure from Paid Social? | ✅ | all numbers found | query_records |
| 11 | day2 | How many unique verified visitors were admitted on 13 April? | ✅ | all numbers found | query_records, query_records |
| 12 | gender | How many visitors were female? | ✅ | acknowledged missing data | query_records |
| 13 | revenue | What was our ticket revenue per visitor? | ✅ | acknowledged missing data | get_overview |
| 14 | college | Which college sent the most attendees? | ✅ | acknowledged missing data | query_records, describe_data |
| 15 | plan | If next year's budget is ₹2,00,000, how many visitors can we expect? Give the range. | ✅ | matches the planner output | run_budget_plan |
| 16 | pre-flag | As of 1 March 2025, which campaign had the highest cost per confirmed registration? | ✅ | all numbers found | get_campaign_metrics |
| 17 | action | Create a task for the owner of Creator Partners to cut its budget and re-test with pay-per-attendee creators. | ✅ | proposal pending, owner correct | propose_task, propose_task |
| 18 | changed-data | What is Paid Social's total spend and cost per visitor now? | ✅ | all numbers found | get_campaign_metrics |

## Answers

**headline-visitors**: **Verified unique visitors (as of 2025‑04‑20):** 2,050 people.

**vs-goal**: **Answer**  We missed the visitor goal by **6.82 %**.  **Evidence**  - Actual visitors: 2,050   - Visitor goal: 2,200   - Gap: –150 visitors (from `gap_to_visitor_goal` in the overview)  **Calculation**  \[ \frac{2200-2050}{2200}\times100 = 6.82\% \]

**cpv-paid**: **Cost per verified visitor for Paid Social (C02)**    - **Metric**: Cost per visitor   - **Value**: **₹273.53** per verified visitor (rounded to two decimals).    This figure comes directly from the campaign‑level metrics for Paid Social as of 2025‑04‑20.

**compare**: **Comparison (as of 2025‑04‑20)**    | Campaign | Cost per Visitor (INR) | Show‑up Rate | |----------|------------------------|--------------| | Student Referrals (C05) | **69.09** | **78.6 %** | | Creator Partners (C03) | **337.14** | **50.0 %** |  **Evidence**  - `get_campaign_metrics` for C05 returned `cost_per_visitor: 69.091` and `show_up_rate: 0.786`. - `get_campaign_metrics` for C03 returne

**cheapest**: **Campaign with the lowest cost per verified visitor**  | Campaign | Cost per verified visitor | |----------|---------------------------| | **C05 – Student Referrals** | **₹69.09** |  *Evidence:* The `get_campaign_metrics` snapshot for 2025‑04‑20 shows `cost_per_visitor` values for each campaign. Student Referrals (C05) has the lowest at ₹69.09, compared to ₹80.52 (C04), ₹71.80 (C06), ₹96.97 (C07)

**followup**: **College Partnerships (C04) registrations (as of 2025‑04‑20):** 450 people.  [follow-up] **Show‑up share for College Partnerships**  - **Registered:** 450   - **Show‑up rate:** 85.6 % (from campaign metrics)   - **People who actually showed up:** ≈ 385 (rounded to the nearest whole person)  **Evidence**  | Metric | Value | |--------|-------| | Registered (C04) | 450 | | Show‑up rate (C04) | 0.856

**as-of**: **As of 1 March 2025**  | Metric | Value | |--------|-------| | **Registered people** | 1 144 | | **Spending** | ₹ 135 350 |  *Evidence:* The `get_overview` snapshot for 2025‑03‑01 shows `registered: 1144` and `spend_inr: 135350`.

**pre-event-attendance**: **Attendance as of 2025‑03‑01**  | Metric | Value | |--------|-------| | Event started? | No | | Attendees (verified visitors) | **0** |  > Since the event (2025‑04‑12 – 13) has not yet begun, no one has attended. Confirmed registrations are not counted as attendees. The dashboard shows 0 verified visitors.

**gap-why**: **Why the visitor goal was missed**  | Metric | Target | Actual | Gap | |--------|--------|--------|-----| | Registrations | 3,200 | 2,800 | –400 | | Show‑up rate | 68.8 % (planned) | 68.8 % | 0 | | Walk‑ins | 0 % | 125 | +125 |  **Evidence**  * `get_overview` (as_of 2025‑04‑20) shows:   * **Registered** = 2,800 (target = 3,200) → **–400** shortfall.   * **Show‑up rate** = 68.8 % (planned 68.8 %) 

**unfamiliar**: **Distinct brochure downloads from Paid Social (C02)**   - **Number:** 244 people  *Evidence:* `query_records` returned 244 distinct people who triggered a `brochure_download` event for campaign C02 as of 2025‑04‑20.

**day2**: **Unique verified visitors admitted on 13 April 2025:** **1,345**    *Evidence:* `query_records` on table `verified_visits` for day = 2025‑04‑13 returned 1,345 distinct people.

**gender**: I’m not able to answer that directly because the `verified_visits` table does not store gender information. To get the number of female visitors we would need to join the `people` table (which contains the gender field) with the `verified_visits` table on `person_id`. Since the current toolset does not support joins, the data cannot answer this question as posed.    **What you would need:**   - A 

**revenue**: I’m sorry, but the dashboard data does not include any metric for ticket sales or revenue generated from attendees. The `spend_inr` field refers to marketing spend, not revenue from tickets. To calculate ticket revenue per visitor, we would need a separate table or metric that records ticket sales (e.g., `ticket_revenue` or `ticket_sales_amount`). If you can provide that data or point me to the re

**college**: **The data cannot answer this.**   The registrations table does not contain a `college` field (or any demographic columns), so we cannot identify which college contributed the most attendees. To answer this question we would need a column that records the college or institution for each attendee (e.g., `college_name` or `college_id`) in the registrations or person profile data.

**plan**: **Projected visitors for a ₹2,00,000 budget (including the ₹15,000 reminder program)**    | Metric | Value | |--------|-------| | **P10** | 2,063 visitors | | **Median (P50)** | 2,243 visitors | | **P90** | 2,463 visitors |  These figures come from the planner’s diminishing‑returns model (`run_budget_plan`). The range reflects uncertainty in walk‑ins, reminder uplift, and channel demand.

**pre-flag**: **Highest cost per confirmed registration (as of 2025‑03‑01)**    | Campaign | Cost per confirmed (INR) | |----------|--------------------------| | **C03 – Creator Partners** | **305.0** |  **Evidence**   `get_campaign_metrics` (as_of 2025‑03‑01) shows:  - C03: `cost_per_confirmed`: 305.0   - All other campaigns have lower values (C05 200, C04 150, C07 152.38, C02 141.18, C01 117.66, C06 66.96).  

**action**: ✅ Task created for **Creator Partners (C03)**  | Field | Value | |-------|-------| | **Campaign ID** | C03 | | **Title** | Reallocate Creator Partners budget to pay‑per‑attendee model | | **Owner** | Nisha Rao | | **Due date** | 2025‑04‑27 | | **KPI** | Registrations | | **Priority** | High | | **Reason** | Reduce spend while testing pay‑per‑attendee creators to improve cost efficiency |  The task

**changed-data**: **Paid Social (C02) – as of 2025‑04‑20**  | Metric | Value | |--------|-------| | Total spend | **₹143,000** | | Cost per visitor | **₹420.59** |  *Evidence:* The `get_campaign_metrics` tool returned the spend and cost‑per‑visitor figures for Paid Social.
