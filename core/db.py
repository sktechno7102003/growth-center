"""Storage layer.

One SQLAlchemy engine for everything. Locally it is a SQLite file; in deployment set
DATABASE_URL to a hosted Postgres (for example Supabase) and nothing else changes.

Two kinds of tables:
- src_*  : the attendee source pack exactly as uploaded (duplicates kept, so the data
           quality panel can show what was removed).
- app tables: campaign_plan, tasks, decision_log, meta. These hold what the team edits.
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ORIGINAL_XLSX = DATA_DIR / "attendee_dataset_original.xlsx"

# Sheet name in the source workbook -> table name in the database
SHEETS = {
    "Event": "src_event",
    "Targets": "src_targets",
    "Campaigns": "src_campaigns",
    "Daily Marketing": "src_daily",
    "People": "src_people",
    "Interest and Engagement": "src_interactions",
    "Registrations": "src_registrations",
    "Registration History": "src_reg_history",
    "Check-ins": "src_checkins",
}

# Columns each sheet must have for the metrics to work (used to validate uploads)
REQUIRED_COLUMNS = {
    "Targets": ["effective_at", "identified_external_people_goal", "registration_goal",
                "unique_external_visitors_goal", "marketing_budget_inr", "target_version"],
    "Campaigns": ["campaign_id", "campaign_name", "channel", "owner_name"],
    "Daily Marketing": ["activity_id", "campaign_id", "activity_date", "impressions", "clicks",
                        "reported_reach", "landing_page_sessions", "registration_starts",
                        "marketing_spend_inr"],
    "People": ["person_id", "person_type", "first_seen_at", "first_campaign_id"],
    "Interest and Engagement": ["interaction_id", "person_id", "campaign_id", "occurred_at", "event_type"],
    "Registrations": ["registration_id", "person_id", "campaign_id", "registered_at"],
    "Registration History": ["history_id", "registration_id", "person_id", "effective_at", "status"],
    "Check-ins": ["event_id", "person_id", "registration_id", "campaign_id", "occurred_at",
                  "result", "verification", "source"],
}

_ENGINE = None


def engine():
    global _ENGINE
    if _ENGINE is None:
        url = os.getenv("DATABASE_URL") or f"sqlite:///{DATA_DIR / 'growth_center.db'}"
        _ENGINE = create_engine(url, future=True)
    return _ENGINE


def read_table(name: str) -> pd.DataFrame:
    with engine().connect() as c:
        return pd.read_sql(text(f"SELECT * FROM {name}"), c)


def write_table(df: pd.DataFrame, name: str) -> None:
    with engine().begin() as c:
        df.to_sql(name, c, if_exists="replace", index=False)


def table_exists(name: str) -> bool:
    from sqlalchemy import inspect
    return inspect(engine()).has_table(name)


def execute(sql: str, params: dict | None = None) -> None:
    with engine().begin() as c:
        c.execute(text(sql), params or {})


# ---------------------------------------------------------------- meta / versioning
def data_version() -> int:
    """Bumps every time source data or app tables change, so caches refresh."""
    if not table_exists("meta"):
        return 0
    df = read_table("meta")
    row = df[df["key"] == "data_version"]
    return int(row["value"].iloc[0]) if len(row) else 0


def bump_version() -> None:
    v = data_version() + 1
    write_table(pd.DataFrame([{"key": "data_version", "value": str(v)},
                              {"key": "updated_at", "value": datetime.now().isoformat(timespec="seconds")}]),
                "meta")


# ---------------------------------------------------------------- source data
def validate_workbook(xl: pd.ExcelFile) -> list[str]:
    problems = []
    for sheet in SHEETS:
        if sheet not in xl.sheet_names:
            problems.append(f"Missing sheet: {sheet}")
            continue
        cols = set(xl.parse(sheet, nrows=0).columns)
        missing = [c for c in REQUIRED_COLUMNS.get(sheet, []) if c not in cols]
        if missing:
            problems.append(f"{sheet}: missing columns {missing}")
    return problems


def load_workbook(path_or_buffer) -> list[str]:
    """Replace all src_* tables with the workbook. Returns a list of problems (empty = ok)."""
    xl = pd.ExcelFile(path_or_buffer)
    problems = validate_workbook(xl)
    if problems:
        return problems
    for sheet, table in SHEETS.items():
        write_table(xl.parse(sheet), table)
    bump_version()
    return []


def init_app_tables(force: bool = False) -> None:
    """Create the team-editable tables. Campaign plan starts from the source campaigns."""
    if force or not table_exists("campaign_plan"):
        camps = read_table("src_campaigns")
        daily = read_table("src_daily").drop_duplicates("activity_id")
        spend = daily.groupby("campaign_id")["marketing_spend_inr"].sum()
        plan = pd.DataFrame({
            "campaign_id": camps["campaign_id"],
            "campaign_name": camps["campaign_name"],
            "channel": camps["channel"],
            "owner_name": camps["owner_name"],
            "status": "Active",
            "planned_budget_inr": camps["campaign_id"].map(spend).fillna(0).astype(int),
            "notes": "",
        })
        write_table(plan, "campaign_plan")
    if force or not table_exists("tasks"):
        write_table(pd.DataFrame(columns=[
            "task_id", "title", "campaign_id", "owner_name", "due_date", "status", "priority",
            "kpi", "baseline_as_of", "source", "created_at", "completed_at", "notes",
        ]), "tasks")
    if force or not table_exists("decision_log"):
        write_table(pd.DataFrame(columns=[
            "decision_id", "logged_at", "as_of", "campaign_id", "decision", "evidence", "made_by", "task_id",
        ]), "decision_log")


def ensure_initialised() -> None:
    if not table_exists("src_people"):
        load_workbook(ORIGINAL_XLSX)
        init_app_tables(force=True)
        seed_demo_rows()
    else:
        init_app_tables(force=False)


def reset_to_original() -> None:
    load_workbook(ORIGINAL_XLSX)
    init_app_tables(force=True)
    seed_demo_rows()
    bump_version()


def seed_demo_rows() -> None:
    """A few realistic tasks so the manager does not open empty. Clearly marked as seeded."""
    tasks = pd.DataFrame([
        {"task_id": 1, "title": "Cap Paid Social at retargeting only; pause cold audiences",
         "campaign_id": "C02", "owner_name": "Arjun Verma", "due_date": "2025-03-10", "status": "Done",
         "priority": "High", "kpi": "cost_per_registration", "baseline_as_of": "2025-03-02",
         "source": "seed", "created_at": "2025-03-02T10:00:00", "completed_at": "2025-03-10T18:00:00",
         "notes": "Seeded demo task."},
        {"task_id": 2, "title": "Launch group passes with 10 more college clubs",
         "campaign_id": "C04", "owner_name": "Meera Iyer", "due_date": "2025-03-20", "status": "In progress",
         "priority": "High", "kpi": "registrations", "baseline_as_of": "2025-03-09",
         "source": "seed", "created_at": "2025-03-09T10:00:00", "completed_at": None,
         "notes": "Seeded demo task."},
        {"task_id": 3, "title": "WhatsApp reminder + QR ticket to all confirmed registrants (10% holdout)",
         "campaign_id": None, "owner_name": "Dev Malhotra", "due_date": "2025-04-10", "status": "To do",
         "priority": "Medium", "kpi": "show_up_rate", "baseline_as_of": "2025-04-05",
         "source": "seed", "created_at": "2025-04-05T10:00:00", "completed_at": None,
         "notes": "Seeded demo task."},
    ])
    write_table(tasks, "tasks")
