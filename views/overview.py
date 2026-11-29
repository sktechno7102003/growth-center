from datetime import timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import metrics as M, tasks as T
from views.common import (ACCENT, BAD, CAMPAIGN_COLORS, FLAG_COLORS, GOOD, PRIMARY, WARN, as_of, ask_copilot,
                          chart, data, flag_badge, inr, kpi_card, num, page_header, pct, style_fig)

D, a = data(), as_of()
h = M.headline(D, a)
proj = M.projection(D, a)

page_header("🎯 Command Center",
            f"Where we stand on {a:%d %b %Y} against the <b>{h['target_version']}</b>. "
            "Every number follows the source rules: external people only, verified admissions, duplicates removed.")

with st.expander("🧪 New here? A 3-minute test of what this product does", expanded=False):
    st.markdown("""
1. **Read the waterfall below**: it explains why we missed the visitor goal.
2. **Sidebar → click *1 Mar***: the whole app replays that day (projections, the March target plan, no future data).
3. **🧮 Budget Planner → set the budget to 200000**: an instant re-plan with a P10/P50/P90 range.
4. **🗂️ Data & Quality → edit a Paid Social spend row → Save**: every page and the copilot recalculate.
5. **🤖 AI Copilot → "Which campaign should we cut and where should the money go?"**, then **"And its show-up rate?"**. Open *How this was calculated* to see each tool call.
6. **🤖 AI Copilot → "How many visitors were female?"**: it says the data cannot answer.
7. **🤖 AI Copilot → "Create a task for the weakest campaign's owner" → Confirm**: the task appears on ✅ Tasks & Decisions.

*Strategy deck, README and code: [github.com/sktechno7102003/growth-center](https://github.com/sktechno7102003/growth-center)*
""")

# ---------------------------------------------------------------- KPI cards
c = st.columns(4)
vis_val = h["visitors"] if h["event_started"] else proj["projected_visitors"]
vis_sub = (f"of {num(h['visitor_goal'])} goal · {pct(h['visitors'] / h['visitor_goal'])}" if h["event_started"]
           else f"projected (run-rate) · goal {num(h['visitor_goal'])}")
kpi_card(c[0], "🎟️ Verified unique visitors" + ("" if h["event_started"] else " (projected)"), num(vis_val), vis_sub,
         GOOD if vis_val >= h["visitor_goal"] else ACCENT, vis_val / h["visitor_goal"])
kpi_card(c[1], "📝 Registered people", num(h["registered"]),
         f"of {num(h['registration_goal'])} goal · {pct(h['registered'] / h['registration_goal'])}",
         PRIMARY, h["registered"] / h["registration_goal"])
kpi_card(c[2], "👀 Identified people", num(h["identified_people"]),
         f"of {num(h['identified_goal'])} goal · {pct(h['identified_people'] / h['identified_goal'])}",
         "#0EA5E9", h["identified_people"] / h["identified_goal"])
kpi_card(c[3], "💸 Spend vs budget", inr(h["spend_inr"]),
         f"of {inr(h['budget_inr'])} · cost/registration {inr(h['cost_per_registration'])}",
         WARN if h["spend_inr"] > h["budget_inr"] else "#8B5CF6", h["spend_inr"] / h["budget_inr"])
st.write("")

# ---------------------------------------------------------------- funnel + gap waterfall
left, right = st.columns([1.05, 1])
with left:
    f = M.funnel(D, a)
    ppl = f[f["kind"] == "people"].reset_index(drop=True)
    colors = ["#818CF8", PRIMARY, "#7C3AED", ACCENT]
    fig = go.Figure(go.Funnel(y=ppl["stage"], x=ppl["count"], textinfo="value+percent previous",
                              marker=dict(color=colors[: len(ppl)]), connector=dict(line=dict(color="#E2E8F0"))))
    fig.update_layout(title="People funnel (identified → visited)")
    chart(style_fig(fig, 340, legend=False))
    anon = f[f["kind"] == "anonymous"]
    st.caption(f"Top of funnel (anonymous platform counts, not unique people): reported reach {num(anon.iloc[0]['count'])}, "
               f"clicks {num(anon.iloc[1]['count'])}. Visitors include {num(h['walk_ins'])} walk-ins with no registration.")

with right:
    g = M.gap_decomposition(D, a)
    label_end = "Actual visitors" if g["basis"] == "actual" else "Projected visitors"
    fig = go.Figure(go.Waterfall(
        x=["Visitor goal", "Registration volume", "Show-up rate", "Walk-ins", label_end],
        measure=["absolute", "relative", "relative", "relative", "total"],
        y=[g["visitor_goal"], g["registration_effect"], g["show_up_effect"], g["walk_in_effect"], 0],
        text=[num(g["visitor_goal"]), f"{g['registration_effect']:+,}", f"{g['show_up_effect']:+,}",
              f"{g['walk_in_effect']:+,}", num(g["visitors"])], textposition="outside",
        increasing=dict(marker=dict(color=GOOD)), decreasing=dict(marker=dict(color=BAD)),
        totals=dict(marker=dict(color=PRIMARY)), connector=dict(line=dict(color="#CBD5E1"))))
    fig.update_layout(title=f"Why we are {abs(g['gap']):,} {'above' if g['gap'] >= 0 else 'below'} the visitor goal")
    fig.update_yaxes(range=[0, max(g["visitor_goal"], g["visitors"]) * 1.25])
    chart(style_fig(fig, 340, legend=False))
    st.caption(f"Planned show-up = visitor goal ÷ registration goal = {pct(g['planned_show_up_rate'], 1)}. "
               "Registration volume effect = (registered − registration goal) × planned show-up.")

# ---------------------------------------------------------------- pacing
cum = M.cumulative_daily(D, a)
days = pd.date_range(D.history_start, D.event_start, freq="D")
tg = D.targets.sort_values("effective_at")
goal_at = [int(tg[tg["effective_at"] <= d + pd.Timedelta(days=1)]["registration_goal"].iloc[-1]) if (tg["effective_at"] <= d + pd.Timedelta(days=1)).any()
           else int(tg["registration_goal"].iloc[0]) for d in days]
pace = [g_ * (i + 1) / len(days) for i, g_ in enumerate(goal_at)]
fig = go.Figure()
fig.add_scatter(x=days, y=pace, name="Target pace (linear to goal)", line=dict(color="#94A3B8", dash="dot"))
fig.add_scatter(x=cum["date"], y=cum["registrations"], name="Registered (cumulative)", line=dict(color=PRIMARY, width=3),
                fill="tozeroy", fillcolor="rgba(79,70,229,0.08)")
if proj["method"] == "run-rate":
    fig.add_scatter(x=[pd.Timestamp(a), pd.Timestamp(D.event_start)], y=[h["registered"], proj["projected_registrations"]],
                    name=f"Projection ({proj['run_rate_per_day']}/day)", line=dict(color=ACCENT, dash="dash", width=3))
fig.add_vline(x=pd.Timestamp(D.event_start).timestamp() * 1000, line=dict(color=ACCENT, width=1))
fig.add_annotation(x=pd.Timestamp(D.event_start), y=max(goal_at), text="Event", showarrow=False, yshift=10, font=dict(color=ACCENT))
fig.update_layout(title="Registration pacing vs target", yaxis_title="People")
l2, r2 = st.columns([1.4, 1])
with l2:
    chart(style_fig(fig, 330))
with r2:
    sp = go.Figure()
    sp.add_scatter(x=cum["date"], y=cum["spend_inr"], name="Spend (cumulative)", line=dict(color="#8B5CF6", width=3),
                   fill="tozeroy", fillcolor="rgba(139,92,246,0.10)")
    sp.add_hline(y=h["budget_inr"], line=dict(color=BAD, dash="dash"), annotation_text=f"Budget {inr(h['budget_inr'])}")
    sp.update_layout(title="Spend vs approved budget", yaxis_title="INR")
    chart(style_fig(sp, 330, legend=False))

# ---------------------------------------------------------------- needs attention
st.markdown("### 🚦 Needs attention")
t = M.campaign_table(D, a)
attention = t[t["flag"].isin(["Stop / cut", "Change"])]
scale = t[t["flag"] == "Scale"]
if attention.empty:
    st.success("No campaign is flagged Stop or Change at this date.")
for _, r in attention.iterrows():
    with st.container(border=True):
        cc = st.columns([3, 1, 1])
        cc[0].markdown(f"{flag_badge(r['flag'])} &nbsp; **{r['campaign_name']}** · owner {r['owner_name']}<br>"
                       f"<span style='color:#475569;font-size:14px'>{r['flag_reason']}</span>", unsafe_allow_html=True)
        kpi = "cost_per_visitor" if h["event_started"] else "cost_per_confirmed"
        if cc[1].button("➕ Create task", key=f"task_{r['campaign_id']}"):
            tid = T.create_task(f"{'Cut' if r['flag'] == 'Stop / cut' else 'Fix'} {r['campaign_name']}: {r['flag_reason'][:80]}",
                                r["owner_name"], str(a + timedelta(days=7)), r["campaign_id"], "High", kpi, str(a), "dashboard flag")
            st.toast(f"Task #{tid} created for {r['owner_name']}", icon="✅")
        with cc[2]:
            ask_copilot(f"Why is {r['campaign_name']} flagged '{r['flag']}' and what should we do about it?", key=f"ask_{r['campaign_id']}")
if not scale.empty:
    st.markdown("**🟢 Scale candidates:** " + " · ".join(f"{n} ({inr(v)} per {'visitor' if h['event_started'] else 'confirmed'})"
                for n, v in zip(scale["campaign_name"], scale["cost_per_visitor" if h["event_started"] else "cost_per_confirmed"])))
