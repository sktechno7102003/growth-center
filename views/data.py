import io

import pandas as pd
import streamlit as st

from core import db, metrics as M
from views.common import as_of, data, page_header

D, a = data(), as_of()
page_header("🗂️ Data & Quality", "What was cleaned, what the data cannot tell us, and how to change it. "
            "Any change here recalculates every page and the copilot immediately.")

# ---------------------------------------------------------------- quality
st.markdown("### 🧹 Cleaning applied (raw → counted)")
q = D.quality
rows = [{"Table": k, "Raw rows": v["raw_rows"], "Exact duplicates removed": v["duplicates_removed"], "Kept": v["kept"]}
        for k, v in q.items() if isinstance(v, dict) and "raw_rows" in v]
st.dataframe(pd.DataFrame(rows), hide_index=True)
c = st.columns(4)
c[0].metric("External people (counted)", f"{q['External people']:,}")
c[1].metric("Internal / staff / test (excluded)", sum(v for k, v in q["Excluded people"].items() if k != "external"))
c[2].metric("Check-ins not admitted+verified", q["Check-in results"].get("denied", 0) + q["Check-in results"].get("pending", 0)
            + q["Check-in verification"].get("unverified", 0), help="Denied, pending or unverified (can overlap).")
c[3].metric("Vendor credit rows (negative spend)", q["Vendor credit rows (negative spend)"])

st.markdown("### 🚫 What this data cannot answer")
for lim in M.DATA_LIMITS:
    st.markdown(f"- {lim}")

# ---------------------------------------------------------------- edit
st.markdown("### ✏️ Edit campaign data")
st.caption("Change spend or activity rows (or add a new row) and save. Use this to test how the dashboard and copilot react to changed data.")
daily = db.read_table("src_daily")
camp = st.selectbox("Campaign", ["All"] + D.campaigns["campaign_name"].tolist())
view = daily if camp == "All" else daily[daily["campaign_name"] == camp]
edited = st.data_editor(view, num_rows="dynamic", key="daily_editor", hide_index=True, height=320)
if st.button("💾 Save campaign data", type="primary"):
    rest = daily if camp == "All" else daily[daily["campaign_name"] != camp]
    new = edited if camp == "All" else pd.concat([rest, edited], ignore_index=True)
    if camp != "All":
        new = new.copy()
    db.write_table(new, "src_daily")
    db.bump_version()
    st.success(f"Saved {len(edited)} rows. All analytics recalculated.")
    st.rerun()

# ---------------------------------------------------------------- upload / reset / download
st.markdown("### 📤 Replace or reset the dataset")
u1, u2, u3 = st.columns(3)
with u1:
    up = st.file_uploader("Upload a workbook with the same sheets", type=["xlsx"])
    if up is not None and st.button("Load uploaded workbook"):
        problems = db.load_workbook(up)
        if problems:
            st.error("Not loaded:\n- " + "\n- ".join(problems))
        else:
            db.init_app_tables(force=False)
            st.success("Loaded. Tasks and decisions were kept.")
            st.rerun()
with u2:
    st.write("")
    if st.button("↩️ Reset to original source data"):
        db.reset_to_original()
        st.success("Original data restored (tasks and plan reset to demo state).")
        st.rerun()
with u3:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for sheet, table in db.SHEETS.items():
            db.read_table(table).to_excel(xw, sheet_name=sheet, index=False)
        db.read_table("tasks").to_excel(xw, sheet_name="App tasks", index=False)
        db.read_table("decision_log").to_excel(xw, sheet_name="App decisions", index=False)
    st.download_button("⬇️ Download current data (.xlsx)", buf.getvalue(), "growth_center_data.xlsx")
st.caption(f"Data version {db.data_version()} · storage: {'hosted database' if 'sqlite' not in str(db.engine().url) else 'local SQLite file'}")
