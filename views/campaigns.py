import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import metrics as M, tasks as T
from views.common import (CAMPAIGN_COLORS, FLAG_COLORS, PRIMARY, as_of, ask_copilot, chart, data, inr, page_header,
                          pct, style_fig)

D, a = data(), as_of()
t = M.campaign_table(D, a)
started = a >= D.event_start
cost_col = "cost_per_visitor" if started else "cost_per_confirmed"
rate_col = "show_up_rate" if started else "confirm_rate"
cost_lbl = "Cost per verified visitor" if started else "Cost per confirmed registration"
rate_lbl = "Show-up rate" if started else "Confirm rate"

page_header("📣 Campaigns", f"Campaign-level KPIs and Scale / Keep / Change / Stop flags as of {a:%d %b %Y}. "
            f"Before the event the flags use {cost_lbl.lower()}; after it they use cost per verified visitor and show-up.")

# ---------------------------------------------------------------- flag table
show = t[["flag", "campaign_name", "owner_name", "spend_inr", "registered", "confirmed", "visitors",
          "cost_per_registration", cost_col, rate_col, "registrations_last_14d", "flag_reason"]].copy()
st.dataframe(
    show, hide_index=True,
    column_config={
        "flag": st.column_config.TextColumn("Flag"),
        "campaign_name": "Campaign", "owner_name": "Owner",
        "spend_inr": st.column_config.NumberColumn("Spend", format="₹%d"),
        "registered": st.column_config.NumberColumn("Registered", format="%d"),
        "confirmed": st.column_config.NumberColumn("Confirmed", format="%d"),
        "visitors": st.column_config.NumberColumn("Visitors", format="%d"),
        "cost_per_registration": st.column_config.NumberColumn("₹ / registration", format="₹%.0f"),
        cost_col: st.column_config.NumberColumn(f"₹ / {'visitor' if started else 'confirmed'}", format="₹%.0f"),
        rate_col: st.column_config.ProgressColumn(rate_lbl, min_value=0, max_value=1, format="percent"),
        "registrations_last_14d": st.column_config.NumberColumn("Regs last 14d", format="%d"),
        "flag_reason": st.column_config.TextColumn("Why", width="large"),
    })
with st.expander("How flags are decided (thresholds)"):
    th = M.THRESHOLDS
    st.markdown(f"""
- **Stop / cut**: cost per outcome ≥ {th['stop_cost_ratio']:.0%} of the blended average.
- **Change**: cost between {th['change_cost_ratio']:.0%} and {th['stop_cost_ratio']:.0%} of blended; or (after event) show-up < {th['low_show_up']:.0%};
  or (before event) cost per registration up ≥ {th['fatigue_increase']:.0%} vs the previous 14 days, or confirm rate < {th['min_confirm_rate']:.0%}.
- **Scale**: cost ≤ {th['scale_cost_ratio']:.0%} of blended (and, after the event, show-up ≥ {th['min_show_up_to_scale']:.0%}).
- **Keep**: everything else. Outcome = confirmed registrations before the event, verified visitors after it.
""")

# ---------------------------------------------------------------- charts
c1, c2 = st.columns(2)
with c1:
    out_lbl = "visitors" if started else "confirmed registrations"
    s = t.sort_values("spend_share")
    fig = go.Figure()
    fig.add_bar(y=s["campaign_name"], x=s["spend_share"], name="Share of spend", orientation="h", marker_color="#CBD5E1",
                text=[pct(v) for v in s["spend_share"]], textposition="outside")
    fig.add_bar(y=s["campaign_name"], x=s["outcome_share"], name=f"Share of {out_lbl}", orientation="h",
                marker_color=[CAMPAIGN_COLORS.get(n, PRIMARY) for n in s["campaign_name"]],
                text=[pct(v) for v in s["outcome_share"]], textposition="outside")
    fig.update_layout(title=f"Where the money went vs where the {out_lbl} came from", barmode="group", xaxis_tickformat=".0%",
                      xaxis_range=[0, max(s["spend_share"].max(), s["outcome_share"].max()) * 1.25])
    chart(style_fig(fig, 420))
with c2:
    blended = t["spend_inr"].sum() / max(t["visitors" if started else "confirmed"].sum(), 1)
    avg_rate = t[rate_col].mean()
    fig = go.Figure()
    pos = {"Student Referrals": "middle left", "Organic Search": "bottom right", "College Partnerships": "top center",
           "Community Groups": "middle right", "Campus Ambassadors": "bottom center"}
    for _, r in t.iterrows():
        if pd.isna(r[cost_col]):
            continue
        fig.add_scatter(x=[r[cost_col]], y=[r[rate_col]], mode="markers+text", name=r["campaign_name"],
                        text=[r["campaign_name"]], textposition=pos.get(r["campaign_name"], "top center"), textfont=dict(size=12),
                        marker=dict(size=max(r["spend_inr"] / 2500, 12), color=CAMPAIGN_COLORS.get(r["campaign_name"], PRIMARY),
                                    opacity=0.8, line=dict(color="white", width=2)))
    fig.add_vline(x=blended, line=dict(color="#64748B", dash="dash"))
    fig.add_hline(y=avg_rate, line=dict(color="#64748B", dash="dash"))
    xmax = max(t[cost_col].max() * 1.15, blended * 1.5)
    fig.add_annotation(x=0, y=1.04, xanchor="left", text="<b>SCALE</b>: cheap and they show up", showarrow=False, font=dict(color="#10B981"))
    fig.add_annotation(x=xmax, y=1.04, xanchor="right", text="<b>FIX COST</b>", showarrow=False, font=dict(color="#F59E0B"))
    fig.add_annotation(x=xmax, y=0.40, xanchor="right", text="<b>CUT</b>: expensive and they do not show up", showarrow=False, font=dict(color="#EF4444"))
    fig.add_annotation(x=0, y=0.40, xanchor="left", text="<b>FIX SHOW-UP</b>", showarrow=False, font=dict(color="#F59E0B"))
    fig.update_layout(title=f"Efficiency matrix: {cost_lbl.lower()} vs {rate_lbl.lower()} (bubble = spend)",
                      xaxis_title=f"{cost_lbl} (₹) · dashed = blended {inr(blended)}", yaxis_title=rate_lbl,
                      yaxis_tickformat=".0%", yaxis_range=[0.36, 1.08], xaxis_range=[0, xmax], showlegend=False)
    chart(style_fig(fig, 420, legend=False))

# ---------------------------------------------------------------- drill-down
st.markdown("### 🔎 Campaign drill-down")
pick = st.selectbox("Campaign", t["campaign_name"].tolist())
row = t[t["campaign_name"] == pick].iloc[0]
d1, d2 = st.columns([1, 1.4])
with d1:
    f = M.funnel(D, a, row["campaign_id"])
    ppl = f[f["kind"] == "people"]
    col = CAMPAIGN_COLORS.get(pick, PRIMARY)
    fig = go.Figure(go.Funnel(y=ppl["stage"], x=ppl["count"], textinfo="value+percent initial", marker=dict(color=col)))
    fig.update_layout(title=f"{pick}: people funnel")
    chart(style_fig(fig, 300, legend=False))
with d2:
    w = M.weekly(D, a)
    w = w[w["campaign_id"] == row["campaign_id"]]
    fig = go.Figure()
    fig.add_bar(x=w["week"], y=w["registrations"], name="Registrations", marker_color=col, opacity=0.85)
    fig.add_scatter(x=w["week"], y=w["cost_per_registration"].where(w["registrations"] >= 10), name="₹ per registration (weeks with ≥10 regs)", yaxis="y2",
                    line=dict(color="#0F172A", width=3), mode="lines+markers")
    fig.update_layout(title=f"{pick}: weekly registrations and cost per registration",
                      yaxis=dict(title="Registrations"), yaxis2=dict(title="₹ / registration", overlaying="y", side="right"))
    chart(style_fig(fig, 300))
st.caption(f"**Why flagged {row['flag']}:** {row['flag_reason']}")
ask_copilot(f"Give me a diagnosis of {pick}: what is working, what is not, and what you would change.", key="ask_drill")

# ---------------------------------------------------------------- plan editor
st.markdown("### 🛠️ Campaign plan (editable, saved to the database)")
st.caption("Change status, owner or next-cycle budget. Every status or budget change is written to the decision log automatically.")
plan = T.campaign_plan()
edited = st.data_editor(
    plan, hide_index=True, key="plan_editor", disabled=["campaign_id", "campaign_name", "channel"],
    column_config={
        "status": st.column_config.SelectboxColumn("Status", options=T.CAMPAIGN_STATUSES, required=True),
        "planned_budget_inr": st.column_config.NumberColumn("Planned budget (₹)", min_value=0, step=1000, format="₹%d"),
        "owner_name": "Owner", "notes": st.column_config.TextColumn("Notes", width="large"),
    })
tot = int(edited["planned_budget_inr"].sum())
budget = int(M.headline(D, a)["budget_inr"])
st.markdown(f"Planned total **{inr(tot)}** vs approved budget **{inr(budget)}** "
            + ("✅" if tot <= budget else f"⚠️ over by {inr(tot - budget)}"))
if st.button("💾 Save plan", type="primary"):
    changes = T.save_campaign_plan(edited, str(a))
    st.success("Saved. " + ("; ".join(changes) if changes else "No status/budget changes to log."))
