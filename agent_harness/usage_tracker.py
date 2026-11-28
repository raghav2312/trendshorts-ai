
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "monitoring" / "usage.db"


def initialize_database():
    """Create the local database and usage table."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                run_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                provider TEXT NOT NULL,
                model TEXT NOT NULL,
                agent_role TEXT NOT NULL,
                access_type TEXT NOT NULL,
                input_tokens INTEGER,
                output_tokens INTEGER,
                cached_read_tokens INTEGER,
                cached_write_tokens INTEGER,
                actual_cost_usd REAL,
                estimated_cost_usd REAL,
                duration_seconds REAL,
                tests_passed INTEGER,
                tests_total INTEGER,
                status TEXT NOT NULL,
                source_event_id TEXT UNIQUE
            )
        """)

    print(f"Database initialized: {DB_PATH}")


def record_usage(
    run_id,
    task_id,
    provider,
    model,
    agent_role,
    access_type,
    input_tokens,
    output_tokens,
    status,
    actual_cost_usd=None,
    estimated_cost_usd=None,
    cached_read_tokens=None,
    cached_write_tokens=None,
    source_event_id=None,
):
    """Insert one usage event into SQLite."""

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO agent_usage (
                run_id, task_id, provider, model,
                agent_role, access_type,
                input_tokens, output_tokens,
                cached_read_tokens, cached_write_tokens,
                actual_cost_usd, estimated_cost_usd,
                status, source_event_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id, task_id, provider, model,
                agent_role, access_type,
                input_tokens, output_tokens,
                cached_read_tokens, cached_write_tokens,
                actual_cost_usd, estimated_cost_usd,
                status, source_event_id,
            ),
        )


def get_usage_summary():
    """Summarize token usage by provider and model."""

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT
                provider,
                model,
                COUNT(*) AS total_events,
                SUM(input_tokens) AS input_tokens,
                SUM(output_tokens) AS output_tokens,
                SUM(cached_read_tokens) AS cached_tokens,
                SUM(actual_cost_usd) AS actual_cost_usd,
                SUM(estimated_cost_usd) AS estimated_cost_usd
            FROM agent_usage
            GROUP BY provider, model
            ORDER BY provider, model
        """).fetchall()

    return [dict(row) for row in rows]


if __name__ == "__main__":
    initialize_database()
