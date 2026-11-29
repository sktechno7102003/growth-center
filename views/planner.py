import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import metrics as M, model as G, tasks as T
from views.common import ACCENT, BAD, CAMPAIGN_COLORS, GOOD, PRIMARY, as_of, chart, data, inr, num, page_header, style_fig

D, a = data(), as_of()
page_header("🧮 Budget Planner (next edition)",
            "Re-plan in seconds when the budget or constraints change. Response curves come from 2025 data with "
            "diminishing returns; the range shows how wrong we could be.")

# ---------------------------------------------------------------- inputs
with st.container(border=True):
    c = st.columns([1.2, 1, 1, 1.6])
    budget = c[0].number_input("Total marketing budget (₹)", min_value=50000, max_value=1000000, value=300000, step=10000)
    reminders = c[1].toggle("WhatsApp reminders + QR (₹15k)", value=True, help="Show-up lever. Uplift 2–10 pp, mid 6 pp (assumption, tested with a 10% holdout).")
    venue = c[2].number_input("Venue capacity (unique, 2 days)", min_value=1000, value=5000, step=250)
    names = {cid: n for cid, n in D.campaign_names.items()}
    paused = c[3].multiselect("Exclude campaigns", options=list(names), format_func=lambda x: names[x])

s = G.plan_summary(D, budget, reminders, venue, paused)
opt, rng, same = s["optimised"], s["range"], s["same_mix"]
alloc = opt["allocation"]
actual_2025 = M.headline(D, D.history_end)["visitors"]

# ---------------------------------------------------------------- headline numbers
k = st.columns(5)
k[0].metric("Base case (P50)", num(rng["p50"]), f"{(rng['p50'] / actual_2025 - 1):+.0%} vs 2025 ({num(actual_2025)})")
k[1].metric("Stretch (P90)", num(rng["p90"]), f"{(rng['p90'] / actual_2025 - 1):+.0%} vs 2025")
k[2].metric("Downside (P10)", num(rng["p10"]))
k[3].metric("Same budget, 2025 mix", num(same["total_visitors"]), f"{opt['total_visitors'] - same['total_visitors']:+,.0f} from re-allocation")
k[4].metric("Blended ₹ / visitor", inr(opt["cost_per_visitor"]))
if s["over_capacity"]:
    st.warning(f"P90 ({num(rng['p90'])}) exceeds venue capacity ({num(venue)}). Add a second entry slot or cap registrations.")
gate = s["gate"]
if gate:
    st.caption(f"Gate check: 2025 peak hour had {gate['peak_hour_2025']} first admissions ({gate['peak_share']:.0%} of visitors, "
               f"{gate['peak_hour_time_2025'][11:16]} on day 1). At P50 that is ~{gate['projected_peak_hour']:.0f}/hour vs assumed "
               f"capacity {gate['gate_capacity_per_hour']:,}/hour (6 gates × 300 scans) → {'OK ✅' if gate['ok'] else 'over ⚠️'}.")

# ---------------------------------------------------------------- allocation + range
l, r = st.columns([1.25, 1])
with l:
    al = alloc.sort_values("spend_plan")
    fig = go.Figure()
    fig.add_bar(y=al["campaign_name"], x=al["spend_2025"], name="2025 actual", orientation="h", marker_color="#CBD5E1")
    fig.add_bar(y=al["campaign_name"], x=al["spend_plan"], name="Optimised plan", orientation="h",
                marker_color=[CAMPAIGN_COLORS.get(n, PRIMARY) for n in al["campaign_name"]],
                text=[f"{inr(v)} ({d:+,.0f})" for v, d in zip(al["spend_plan"], al["change_vs_2025"])], textposition="outside")
    fig.update_layout(title="Where the next budget goes (vs 2025)", barmode="group", xaxis_title="₹",
                      xaxis_range=[0, max(al["spend_plan"].max(), al["spend_2025"].max()) * 1.45])
    chart(style_fig(fig, 420))
with r:
    hist = np.histogram(rng["samples"], bins=40)
    centers = (hist[1][:-1] + hist[1][1:]) / 2
    colors = [PRIMARY if rng["p10"] <= x <= rng["p90"] else "#CBD5E1" for x in centers]
    fig = go.Figure(go.Bar(x=centers, y=hist[0], marker_color=colors, showlegend=False))
    for lbl, key, col in [("P10", "p10", "#64748B"), ("P50", "p50", ACCENT), ("P90", "p90", GOOD)]:
        fig.add_vline(x=rng[key], line=dict(color=col, width=2, dash="dash"))
        fig.add_annotation(x=rng[key], y=max(hist[0]) * (1.16 if lbl == "P50" else 1.05), text=f"{lbl} {rng[key]:,.0f}", showarrow=False, font=dict(color=col, size=13))
    fig.add_vline(x=actual_2025, line=dict(color=BAD, width=2))
    fig.add_annotation(x=actual_2025, y=max(hist[0]) * 0.5, text=f"2025: {actual_2025:,}", showarrow=False, font=dict(color=BAD), xanchor="right")
    fig.update_layout(title="2,000 simulated outcomes (assumptions varied together)", xaxis_title="Verified visitors",
                      yaxis_visible=False, xaxis_range=[min(actual_2025, rng["samples"].min()) * 0.96, rng["samples"].max() * 1.02])
    chart(style_fig(fig, 420, legend=False))

# ---------------------------------------------------------------- curves + tornado
l2, r2 = st.columns([1.25, 1])
with l2:
    fig = go.Figure()
    for ch in s["channels"]:
        if ch.spend0 <= 0:
            continue
        xs = np.linspace(0, G.CAP_MULTIPLIER * ch.spend0, 60)
        ys = [G.channel_visitors(ch, x) for x in xs]
        col = CAMPAIGN_COLORS.get(ch.campaign_name, PRIMARY)
        fig.add_scatter(x=xs, y=ys, name=ch.campaign_name, line=dict(color=col, width=2.5))
        sp = float(alloc.loc[alloc["campaign_id"] == ch.campaign_id, "spend_plan"].iloc[0])
        fig.add_scatter(x=[ch.spend0], y=[ch.visitors0], mode="markers", marker=dict(color="white", size=10, line=dict(color=col, width=2)),
                        showlegend=False, hovertext=f"{ch.campaign_name} 2025")
        fig.add_scatter(x=[sp], y=[G.channel_visitors(ch, sp)], mode="markers", marker=dict(color=col, size=12, symbol="diamond"),
                        showlegend=False, hovertext=f"{ch.campaign_name} plan")
    fig.update_layout(title="Response curves: flattening = diminishing returns (○ 2025, ◆ plan)",
                      xaxis_title="Channel spend (₹)", yaxis_title="Visitors")
    chart(style_fig(fig, 420))
with r2:
    sens = s["sensitivity"]
    mid = sens["mid"].iloc[0]
    fig = go.Figure()
    fig.add_bar(y=sens["assumption"], x=sens["low"] - mid, base=mid, orientation="h", name="Low case", marker_color="#F43F5E",
                text=[f"{v:,.0f}" for v in sens["low"]], textposition="inside")
    fig.add_bar(y=sens["assumption"], x=sens["high"] - mid, base=mid, orientation="h", name="High case", marker_color="#10B981",
                text=[f"{v:,.0f}" for v in sens["high"]], textposition="inside")
    fig.add_vline(x=mid, line=dict(color="#0F172A"))
    fig.update_layout(title=f"Which assumption moves the target most (mid {mid:,.0f})", barmode="overlay", xaxis_title="Visitors")
    chart(style_fig(fig, 420))
    st.caption("Test the widest bar first: it is the assumption that can break the plan.")

# ---------------------------------------------------------------- table + assumptions
st.markdown("### 📋 Allocation detail")
st.dataframe(alloc[["campaign_name", "spend_2025", "spend_plan", "change_vs_2025", "registrations", "visitors",
                    "cost_per_visitor", "marginal_cost_per_visitor", "beta", "at_cap"]], hide_index=True,
             column_config={"campaign_name": "Campaign", "spend_2025": st.column_config.NumberColumn("2025 spend", format="₹%d"),
                            "spend_plan": st.column_config.NumberColumn("Plan", format="₹%d"),
                            "change_vs_2025": st.column_config.NumberColumn("Change", format="₹%+d"),
                            "registrations": st.column_config.NumberColumn("Registrations", format="%.0f"),
                            "visitors": st.column_config.NumberColumn("Visitors", format="%.0f"),
                            "cost_per_visitor": st.column_config.NumberColumn("Avg ₹/visitor", format="₹%.0f"),
                            "marginal_cost_per_visitor": st.column_config.NumberColumn("Next ₹1k → ₹/visitor", format="₹%.0f"),
                            "beta": st.column_config.NumberColumn("β (returns)", format="%.2f"), "at_cap": "At cap?"})
st.caption(f"Plan visitors = channels {num(opt['channel_visitors'])} + reminder uplift {num(opt['reminder_visitors'])} + walk-ins {num(opt['walk_ins'])}. "
           f"Spend caps: {G.CAP_MULTIPLIER}× 2025 per channel (no evidence beyond that).")

with st.expander("🧾 Assumptions and evidence (fact vs assumption)"):
    rows = [{"Item": f"β {ch.campaign_name}", "Value": ch.beta, "Type": "Evidence + assumption" if ch.channel == "paid_social" else "Assumption",
             "Basis": ch.beta_note + (f" 2025 ₹/registration first half {inr(ch.evidence_cpr_early)}, second half {inr(ch.evidence_cpr_late)}."
                                      if ch.evidence_cpr_early else "")} for ch in s["channels"]]
    rows += [
        {"Item": "2025 spend, visitors, show-up per channel", "Value": "from data", "Type": "Fact (dataset)", "Basis": "Computed live from the source tables."},
        {"Item": "Reminder programme cost", "Value": inr(G.REMINDER_COST_INR), "Type": "Assumption", "Basis": "WhatsApp Business messages + QR ticketing for ~4,000 registrants."},
        {"Item": "Reminder show-up uplift", "Value": "2 / 6 / 10 pp", "Type": "Assumption", "Basis": "To be validated with a 10% holdout before scaling."},
        {"Item": "Walk-ins", "Value": "80 / 125 / 200", "Type": "Fact (125 in 2025) + range", "Basis": "125 verified walk-ins in 2025."},
        {"Item": "Channel demand vs 2025", "Value": "±10% (1 s.d.)", "Type": "Assumption", "Basis": "Year-over-year noise; same city and festival."},
        {"Item": "Efficiency cap at low spend", "Value": f"{G.MAX_EFFICIENCY_GAIN}× 2025", "Type": "Assumption", "Basis": "Stops the curve promising very cheap first rupees."},
    ]
    st.dataframe(pd.DataFrame(rows).astype({"Value": str}), hide_index=True)

if st.button("💾 Save this allocation as the campaign plan", type="primary"):
    T.apply_budget_plan(dict(zip(alloc["campaign_id"], alloc["spend_plan"])), str(a),
                        f"Planner: budget {inr(budget)}, reminders {'on' if reminders else 'off'}, P50 {rng['p50']:,.0f} visitors (P10 {rng['p10']:,.0f}, P90 {rng['p90']:,.0f}).")
    st.success("Saved to the campaign plan and logged in the decision log.")
