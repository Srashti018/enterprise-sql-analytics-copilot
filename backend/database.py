import os
import re
import sqlite3
import pandas as pd

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "enterprise_analytics.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_sample_db() -> None:
    """Seeds an enterprise Sales, Incentives & Employee Recognition SQLite database if not present."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            emp_id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL,
            department TEXT NOT NULL,
            region TEXT NOT NULL,
            role TEXT NOT NULL,
            tenure_years REAL NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales_incentives (
            record_id INTEGER PRIMARY KEY AUTOINCREMENT,
            emp_id INTEGER NOT NULL,
            quarter TEXT NOT NULL,
            quota_usd REAL NOT NULL,
            achieved_usd REAL NOT NULL,
            bonus_payout_usd REAL NOT NULL,
            tier_status TEXT NOT NULL,
            FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS engagement_awards (
            award_id INTEGER PRIMARY KEY AUTOINCREMENT,
            emp_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            points_awarded INTEGER NOT NULL,
            award_month TEXT NOT NULL,
            FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM employees")
    if cursor.fetchone()[0] == 0:
        employees_data = [
            (101, "Aarav Sharma", "Enterprise Sales", "North America", "Senior Account Executive", 4.5),
            (102, "Meera Nair", "Enterprise Sales", "APAC", "Regional Sales Lead", 6.0),
            (103, "Rohan Kulkarni", "Channel Partnerships", "EMEA", "Partner Manager", 3.2),
            (104, "Ananya Verma", "Customer Success", "APAC", "Enterprise CSM", 2.8),
            (105, "Vikram Desai", "Enterprise Sales", "EMEA", "Account Executive", 1.9),
            (106, "Priya Menon", "Product Engineering", "APAC", "Staff AI Engineer", 5.1),
            (107, "Karthik Rao", "Channel Partnerships", "North America", "Channel Director", 7.0),
            (108, "Sneha Joshi", "Customer Success", "EMEA", "Senior CSM", 4.0),
        ]
        cursor.executemany("INSERT INTO employees VALUES (?, ?, ?, ?, ?, ?)", employees_data)

        incentives_data = [
            (101, "2026-Q3", 250000, 312500, 18750, "Platinum"),
            (102, "2026-Q3", 300000, 366000, 21960, "Platinum"),
            (103, "2026-Q3", 200000, 214000, 8560, "Gold"),
            (105, "2026-Q3", 180000, 162000, 2400, "Silver"),
            (107, "2026-Q3", 320000, 371200, 22272, "Platinum"),
            (101, "2026-Q4", 260000, 299000, 14950, "Gold"),
            (102, "2026-Q4", 310000, 387500, 23250, "Platinum"),
            (103, "2026-Q4", 210000, 235200, 11760, "Gold"),
            (105, "2026-Q4", 190000, 199500, 7980, "Gold"),
            (107, "2026-Q4", 330000, 346500, 13860, "Gold"),
        ]
        cursor.executemany(
            "INSERT INTO sales_incentives (emp_id, quarter, quota_usd, achieved_usd, bonus_payout_usd, tier_status) VALUES (?, ?, ?, ?, ?, ?)",
            incentives_data,
        )

        awards_data = [
            (101, "Client Impact", 1500, "2026-10"),
            (102, "Revenue Champion", 2500, "2026-11"),
            (104, "Customer Advocacy", 1200, "2026-10"),
            (106, "Innovation Excellence", 2000, "2026-11"),
            (107, "Partner Growth", 1800, "2026-12"),
            (108, "Retention Star", 1400, "2026-12"),
        ]
        cursor.executemany(
            "INSERT INTO engagement_awards (emp_id, category, points_awarded, award_month) VALUES (?, ?, ?, ?)",
            awards_data,
        )

    conn.commit()
    conn.close()


def get_database_schema() -> dict:
    """Returns table names, row counts, and column metadata for prompt grounding and UI explorer."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = [row[0] for row in cursor.fetchall()]

    schema_info = {}
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table})")
        cols = [{"name": r[1], "type": r[2]} for r in cursor.fetchall()]
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        schema_info[table] = {"row_count": count, "columns": cols}

    conn.close()
    return schema_info


def ingest_csv_to_table(file_bytes: bytes, filename: str) -> dict:
    """Loads an uploaded CSV into a clean SQLite table."""
    clean_name = re.sub(r"[^a-zA-Z0-9_]", "_", os.path.splitext(filename)[0]).lower().strip("_")
    if not clean_name or clean_name[0].isdigit():
        clean_name = f"dataset_{clean_name}"

    from io import BytesIO
    df = pd.read_csv(BytesIO(file_bytes))
    df.columns = [re.sub(r"[^a-zA-Z0-9_]", "_", str(c)).lower().strip("_") for c in df.columns]

    conn = get_connection()
    df.to_sql(clean_name, conn, if_exists="replace", index=False)
    conn.close()

    return {"table_name": clean_name, "rows_loaded": len(df), "columns": list(df.columns)}