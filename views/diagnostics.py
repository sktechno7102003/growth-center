from datetime import timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core import metrics as M
from views.common import CAMPAIGN_COLORS, PRIMARY, as_of, ask_copilot, chart, data, inr, page_header, pct, style_fig

D, a = data(), as_of()
page_header("🔍 Diagnostics", "Where the funnel leaks, what changed, and which cohorts show up. Use this to explain a number, not just report it.")

# ---------------------------------------------------------------- bottleneck heatmap
fb = M.funnel_by_campaign(D, a)
stages = [c for c in fb.columns if "->" in c]
z = fb[stages].values
fig = go.Figure(go.Heatmap(z=z, x=stages, y=fb["campaign_name"], colorscale=[[0, "#FEE2E2"], [0.5, "#FEF3C7"], [1, "#D1FAE5"]],
                           text=[[pct(v) for v in row] for row in z], texttemplate="%{text}", textfont=dict(size=14),
                           showscale=False))
fig.update_layout(title="Stage conversion by campaign (red = weakest)")
c1, c2 = st.columns([1.3, 1])
with c1:
    chart(style_fig(fig, 360, legend=False))
with c2:
    st.markdown("**Bottleneck per campaign** (stage furthest below the average)")
    for _, r in fb.iterrows():
        st.markdown(f"<span style='color:{CAMPAIGN_COLORS.get(r['campaign_name'], PRIMARY)};font-weight:800'>●</span> "
                    f"**{r['campaign_name']}** → {r['bottleneck']} ({pct(r[r['bottleneck']])})", unsafe_allow_html=True)
    ask_copilot("Where is the biggest bottleneck in our funnel and which campaign drives it?", key="ask_bottleneck")

# ---------------------------------------------------------------- weekly trends
st.markdown("### 📈 Weekly trends")
w = M.weekly(D, a)
t1, t2 = st.columns(2)
with t1:
    fig = px.area(w, x="week", y="registrations", color="campaign_name", color_discrete_map=CAMPAIGN_COLORS,
                  title="New registrations per week, by campaign")
    chart(style_fig(fig, 360))
with t2:
    cpr = w[w["registrations"] >= 10]
    fig = px.line(cpr, x="week", y="cost_per_registration", color="campaign_name", color_discrete_map=CAMPAIGN_COLORS,
                  markers=True, title="Cost per registration per week (weeks with ≥10 registrations)")
    fig.update_yaxes(title="₹ per registration")
    chart(style_fig(fig, 360))

# ---------------------------------------------------------------- what changed
st.markdown("### 🔁 What changed between two dates")
cc = st.columns([1, 1, 3])
start = cc[0].date_input("From", value=max(D.history_start, a - timedelta(days=14)), min_value=D.history_start, max_value=a)
end = cc[1].date_input("To", value=a, min_value=D.history_start, max_value=a)
ch = M.change_between(D, start, end)
tot = int(ch["new_registrations"].sum())
fig = go.Figure()
fig.add_bar(x=ch["campaign_name"], y=ch["new_registrations"], marker_color=[CAMPAIGN_COLORS.get(n, PRIMARY) for n in ch["campaign_name"]],
            text=[f"{v:,} · {inr(c)}/reg" if pd.notna(c) else f"{v:,}" for v, c in zip(ch["new_registrations"], ch["period_cost_per_registration"])],
            textposition="outside")
fig.update_layout(title=f"{tot:,} new registrations from {start:%d %b} to {end:%d %b}: who drove them (label = period ₹ per registration)")
chart(style_fig(fig, 340, legend=False))
ask_copilot(f"What changed between {start} and {end}, and what is driving it?", key="ask_change")

# ---------------------------------------------------------------- cohorts + engagement
k1, k2 = st.columns(2)
with k1:
    if a >= D.event_start:
        co = M.cohort_show_up(D, a)
        fig = go.Figure()
        fig.add_bar(x=co["week"], y=co["registered"], name="Registered that week", marker_color="#C7D2FE")
        fig.add_scatter(x=co["week"], y=co["show_up_rate"], name="Show-up rate", yaxis="y2", mode="lines+markers",
                        line=dict(color="#EC4899", width=3))
        fig.update_layout(title="Show-up by registration week (cohorts)", yaxis2=dict(overlaying="y", side="right", tickformat=".0%", range=[0, 1]))
        chart(style_fig(fig, 340))
    else:
        st.info("Cohort show-up appears once the event has started at the selected date.")
with k2:
    e = M.engagement(D, a)
    fig = go.Figure()
    fig.add_bar(x=e["campaign_name"], y=e["email_open_rate"], name="Nurture email open rate", marker_color="#0EA5E9")
    fig.add_bar(x=e["campaign_name"], y=e["opted_out"] / e["nurture_email_sent"].replace(0, pd.NA), name="Opt-outs per email recipient",
                marker_color="#F43F5E")
    fig.update_layout(title="Nurture engagement and opt-outs by campaign", barmode="group", yaxis_tickformat=".0%")
    chart(style_fig(fig, 340))
