import asyncio
import os
import psycopg
from psycopg.rows import dict_row


def _db_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Missing required env var: DATABASE_URL")
    return url


def _init_db_sync() -> None:
    with psycopg.connect(_db_url()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                id UUID PRIMARY KEY,
                prompt TEXT NOT NULL,
                status VARCHAR(32) NOT NULL,
                archive_key TEXT,
                steps_count INT DEFAULT 0,
                startup_ms INT,
                duration_ms INT,
                created_at TIMESTAMPTZ DEFAULT NOW()
            );
            """
        )
        conn.commit()


def _create_run_sync(run_id: str, prompt: str, startup_ms: int | None = None) -> None:
    with psycopg.connect(_db_url()) as conn:
        conn.execute(
            "INSERT INTO runs (id, prompt, status, startup_ms) VALUES (%s, %s, %s, %s)",
            (run_id, prompt, "running", startup_ms),
        )
        conn.commit()


def _complete_run_sync(
    run_id: str, archive_key: str, steps_count: int, duration_ms: int
) -> None:
    with psycopg.connect(_db_url()) as conn:
        conn.execute(
            """
            UPDATE runs
            SET status = %s, archive_key = %s, steps_count = %s, duration_ms = %s
            WHERE id = %s
            """,
            ("completed", archive_key, steps_count, duration_ms, run_id),
        )
        conn.commit()


def _fail_run_sync(run_id: str, steps_count: int, duration_ms: int) -> None:
    with psycopg.connect(_db_url()) as conn:
        conn.execute(
            "UPDATE runs SET status = %s, steps_count = %s, duration_ms = %s WHERE id = %s",
            ("failed", steps_count, duration_ms, run_id),
        )
        conn.commit()


def _get_run_sync(run_id: str) -> dict | None:
    with psycopg.connect(_db_url(), row_factory=dict_row) as conn:
        return conn.execute("SELECT * FROM runs WHERE id = %s", (run_id,)).fetchone()


async def init_db() -> None:
    await asyncio.to_thread(_init_db_sync)


async def create_run(run_id: str, prompt: str, startup_ms: int | None = None) -> None:
    await asyncio.to_thread(_create_run_sync, run_id, prompt, startup_ms)


async def complete_run(
    run_id: str, archive_key: str, steps_count: int, duration_ms: int
) -> None:
    await asyncio.to_thread(_complete_run_sync, run_id, archive_key, steps_count, duration_ms)


async def fail_run(run_id: str, steps_count: int, duration_ms: int) -> None:
    await asyncio.to_thread(_fail_run_sync, run_id, steps_count, duration_ms)


async def get_run(run_id: str) -> dict | None:
    return await asyncio.to_thread(_get_run_sync, run_id)
