"""
database/db_manager.py
-----------------------
Handles all SQLite database operations for the Local Goat Farm Management System.

Responsibilities:
    * Create / initialize the database file (farm_data.db) and all tables.
    * Enforce foreign key relationships.
    * Provide generic + specific helper functions used by every UI module.

This module has NO dependency on any UI framework, so it can be reused/tested
independently of CustomTkinter.
"""

import sqlite3
import os
from datetime import datetime, timedelta
from calendar import monthrange

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
import sys

if getattr(sys, 'frozen', False):
    # Running in a PyInstaller bundle
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Running in normal Python environment
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DB_NAME = os.path.join(BASE_DIR, "farm_data.db")


# ---------------------------------------------------------------------------
# Connection helpers
# ---------------------------------------------------------------------------
def get_connection():
    """Return a new sqlite3 connection with foreign keys enabled and
    row access by column name (sqlite3.Row)."""
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn


def execute_query(query, params=()):
    """Run an INSERT / UPDATE / DELETE statement. Returns lastrowid."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def fetch_all(query, params=()):
    """Run a SELECT query and return a list of sqlite3.Row objects."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def fetch_one(query, params=()):
    """Run a SELECT query and return a single sqlite3.Row (or None)."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Schema initialization
# ---------------------------------------------------------------------------
def _migrate_goat_profile_columns(cur):
    """Safety net: if farm_data.db already existed from an earlier version of
    the app (without source/color/has_horns), add the missing columns instead
    of losing existing goat records."""
    cur.execute("PRAGMA table_info(goat_profile)")
    existing_cols = {row[1] for row in cur.fetchall()}

    if "source" not in existing_cols:
        cur.execute(
            "ALTER TABLE goat_profile ADD COLUMN source TEXT DEFAULT 'Born on Farm'"
        )
    if "color" not in existing_cols:
        cur.execute("ALTER TABLE goat_profile ADD COLUMN color TEXT")
    if "has_horns" not in existing_cols:
        cur.execute(
            "ALTER TABLE goat_profile ADD COLUMN has_horns TEXT DEFAULT 'Unknown'"
        )


def _migrate_soft_delete(cur):
    """Add is_deleted column for Recycle Bin support if missing."""
    tables = ["goat_profile", "health_record", "breeding_record", "finance_record", "feed_inventory"]
    for table in tables:
        cur.execute(f"PRAGMA table_info({table})")
        existing_cols = {row[1] for row in cur.fetchall()}
        if "is_deleted" not in existing_cols:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN is_deleted INTEGER DEFAULT 0")


def initialize_database():
    """Create the database file (if missing) and all required tables."""
    conn = get_connection()
    cur = conn.cursor()

    # A. Goat Profile ---------------------------------------------------
    cur.execute("""
        CREATE TABLE IF NOT EXISTS goat_profile (
            tag_number   TEXT PRIMARY KEY,
            gender       TEXT NOT NULL CHECK(gender IN ('Male', 'Female')),
            breed        TEXT,
            mother_id    TEXT,
            father_id    TEXT,
            source       TEXT DEFAULT 'Born on Farm'
                         CHECK(source IN ('Born on Farm', 'Purchased')),
            dob          TEXT,
            color        TEXT,
            has_horns    TEXT DEFAULT 'Unknown'
                         CHECK(has_horns IN ('Yes', 'No', 'Unknown')),
            status       TEXT NOT NULL DEFAULT 'Active'
                         CHECK(status IN ('Active', 'Sold', 'Dead')),
            FOREIGN KEY (mother_id) REFERENCES goat_profile(tag_number)
                ON DELETE SET NULL ON UPDATE CASCADE,
            FOREIGN KEY (father_id) REFERENCES goat_profile(tag_number)
                ON DELETE SET NULL ON UPDATE CASCADE
        );
    """)
    _migrate_goat_profile_columns(cur)

    # B. Health & Medical Record ------------------------------------------
    cur.execute("""
        CREATE TABLE IF NOT EXISTS health_record (
            record_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            goat_id           TEXT NOT NULL,
            record_type       TEXT NOT NULL
                              CHECK(record_type IN ('Vaccine', 'Deworming', 'Illness')),
            medicine_name     TEXT,
            administered_date TEXT,
            next_due_date     TEXT,
            cost              REAL DEFAULT 0,
            FOREIGN KEY (goat_id) REFERENCES goat_profile(tag_number)
                ON DELETE CASCADE ON UPDATE CASCADE
        );
    """)

    # C. Breeding & Pregnancy ---------------------------------------------
    cur.execute("""
        CREATE TABLE IF NOT EXISTS breeding_record (
            breeding_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            female_id         TEXT NOT NULL,
            male_id           TEXT,
            mating_date       TEXT,
            expected_delivery TEXT,
            status            TEXT NOT NULL DEFAULT 'Pregnant'
                              CHECK(status IN ('Pregnant', 'Delivered', 'Failed')),
            kids_born         INTEGER DEFAULT 0,
            FOREIGN KEY (female_id) REFERENCES goat_profile(tag_number)
                ON DELETE CASCADE ON UPDATE CASCADE,
            FOREIGN KEY (male_id) REFERENCES goat_profile(tag_number)
                ON DELETE SET NULL ON UPDATE CASCADE
        );
    """)

    # D. Finance & Expense Tracking ----------------------------------------
    cur.execute("""
        CREATE TABLE IF NOT EXISTS finance_record (
            transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            date           TEXT NOT NULL,
            type           TEXT NOT NULL CHECK(type IN ('Income', 'Expense')),
            category       TEXT,
            amount         REAL NOT NULL DEFAULT 0,
            description    TEXT
        );
    """)

    # E. Feed & Inventory ----------------------------------------------------
    cur.execute("""
        CREATE TABLE IF NOT EXISTS feed_inventory (
            item_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name      TEXT NOT NULL,
            quantity_added REAL DEFAULT 0,
            date_added     TEXT,
            daily_usage    REAL DEFAULT 0,
            current_stock  REAL DEFAULT 0
        );
    """)

    _migrate_soft_delete(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Shared convenience helpers (used across multiple UI modules)
# ---------------------------------------------------------------------------
def get_all_goat_tags(status=None):
    """Return a list of tag_number strings, optionally filtered by status.
    Used to populate dropdowns (e.g. mother/father, health goat_id, breeding)."""
    if status:
        rows = fetch_all(
            "SELECT tag_number FROM goat_profile WHERE status = ? AND is_deleted = 0 ORDER BY tag_number",
            (status,),
        )
    else:
        rows = fetch_all("SELECT tag_number FROM goat_profile WHERE is_deleted = 0 ORDER BY tag_number")
    return [row["tag_number"] for row in rows]


def get_goat_tags_by_gender(gender, status="Active"):
    """Return tag numbers filtered by gender (and status). Useful for
    breeding module (male/female selectors)."""
    rows = fetch_all(
        "SELECT tag_number FROM goat_profile WHERE gender = ? AND status = ? AND is_deleted = 0 "
        "ORDER BY tag_number",
        (gender, status),
    )
    return [row["tag_number"] for row in rows]


def calculate_expected_delivery(mating_date_str, days=150):
    """Given a mating date string 'YYYY-MM-DD', return the expected delivery
    date string, mating_date + `days` (default 150 for goats)."""
    mating_date = datetime.strptime(mating_date_str, "%Y-%m-%d")
    return (mating_date + timedelta(days=days)).strftime("%Y-%m-%d")


def calculate_age(dob_str):
    """Given a DOB string 'YYYY-MM-DD', return a human-readable age including days."""
    if not dob_str:
        return "-"
    try:
        dob = datetime.strptime(dob_str, "%Y-%m-%d")
    except ValueError:
        return "-"

    today = datetime.now()
    if dob > today:
        return "-"

    years = today.year - dob.year
    months = today.month - dob.month
    days = today.day - dob.day

    if days < 0:
        months -= 1
        prev_month = today.month - 1 if today.month > 1 else 12
        prev_month_year = today.year if today.month > 1 else today.year - 1
        _, days_in_prev_month = monthrange(prev_month_year, prev_month)
        days += days_in_prev_month
    
    if months < 0:
        years -= 1
        months += 12

    parts = []
    if years > 0:
        parts.append(f"{years} yr{'s' if years > 1 else ''}")
    if months > 0:
        parts.append(f"{months} mo")
    if days > 0 or (years == 0 and months == 0) or (years > 0 or months > 0):
        parts.append(f"{days} d")
    
    return " ".join(parts)


def get_total_active_goats():
    row = fetch_one("SELECT COUNT(*) AS cnt FROM goat_profile WHERE status='Active' AND is_deleted = 0")
    return row["cnt"] if row else 0


def get_month_income_expense(year=None, month=None):
    """Return (total_income, total_expense) for the given year/month
    (defaults to current month)."""
    now = datetime.now()
    year = year or now.year
    month = month or now.month
    month_str = f"{year:04d}-{month:02d}"

    income_row = fetch_one(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM finance_record "
        "WHERE type='Income' AND is_deleted = 0 AND strftime('%Y-%m', date) = ?",
        (month_str,),
    )
    expense_row = fetch_one(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM finance_record "
        "WHERE type='Expense' AND is_deleted = 0 AND strftime('%Y-%m', date) = ?",
        (month_str,),
    )
    return income_row["total"], expense_row["total"]


def get_upcoming_health_alerts(days_ahead=14):
    """Health records whose next_due_date is within `days_ahead` days from
    today (including overdue ones)."""
    today = datetime.now().strftime("%Y-%m-%d")
    future = (datetime.now() + timedelta(days=days_ahead)).strftime("%Y-%m-%d")
    return fetch_all(
        "SELECT * FROM health_record WHERE next_due_date IS NOT NULL "
        "AND next_due_date != '' AND next_due_date <= ? AND is_deleted = 0 ORDER BY next_due_date",
        (future,),
    )


def get_upcoming_deliveries(days_ahead=14):
    """Breeding records with status 'Pregnant' whose expected_delivery is
    within `days_ahead` days (including overdue)."""
    future = (datetime.now() + timedelta(days=days_ahead)).strftime("%Y-%m-%d")
    return fetch_all(
        "SELECT * FROM breeding_record WHERE status='Pregnant' "
        "AND expected_delivery IS NOT NULL AND expected_delivery != '' "
        "AND expected_delivery <= ? AND is_deleted = 0 ORDER BY expected_delivery",
        (future,),
    )


def recalc_feed_stock(item_id):
    """current_stock = quantity_added - (daily_usage * days_since_added).
    Simple depletion model; clamps at 0. Called after add/edit/usage update."""
    row = fetch_one("SELECT * FROM feed_inventory WHERE item_id = ?", (item_id,))
    if not row:
        return
    try:
        added_date = datetime.strptime(row["date_added"], "%Y-%m-%d")
        days_elapsed = max((datetime.now() - added_date).days, 0)
    except (ValueError, TypeError):
        days_elapsed = 0

    consumed = row["daily_usage"] * days_elapsed
    stock = max(row["quantity_added"] - consumed, 0)
    execute_query(
        "UPDATE feed_inventory SET current_stock = ? WHERE item_id = ?",
        (stock, item_id),
    )


def get_goat_lineage(tag_number):
    """Fetch the full lineage of a goat for the family tree modal."""
    goat = fetch_one("SELECT * FROM goat_profile WHERE tag_number = ?", (tag_number,))
    if not goat:
        return None
    
    # Children
    children_rows = fetch_all(
        "SELECT tag_number, gender FROM goat_profile WHERE (mother_id = ? OR father_id = ?) AND is_deleted = 0",
        (tag_number, tag_number)
    )
    children = [{"tag_number": r["tag_number"], "gender": r["gender"]} for r in children_rows]
    
    # Grandchildren
    grandchildren = []
    if children:
        child_tags = [c["tag_number"] for c in children]
        placeholders = ",".join("?" * len(child_tags))
        query = f"SELECT tag_number, mother_id, father_id, gender FROM goat_profile WHERE (mother_id IN ({placeholders}) OR father_id IN ({placeholders})) AND is_deleted = 0"
        params = tuple(child_tags) + tuple(child_tags)
        gc_rows = fetch_all(query, params)
        grandchildren = [{"tag_number": r["tag_number"], "mother_id": r["mother_id"], "father_id": r["father_id"], "gender": r["gender"]} for r in gc_rows]
        
    return {
        "goat": dict(goat),
        "children": children,
        "grandchildren": grandchildren
    }


# ---------------------------------------------------------------------------
# Allow running this file directly to (re)initialize the DB for quick testing
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    initialize_database()
    print(f"Database initialized at: {DB_NAME}")
