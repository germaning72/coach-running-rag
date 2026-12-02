"""Perfil del usuario (nivel, objetivo, días por semana) guardado en SQLite."""
import sqlite3
from contextlib import closing

from app.config import settings

LEVELS = {"principiante", "intermedio", "avanzado"}


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS profiles (
               user_id TEXT PRIMARY KEY,
               level TEXT NOT NULL,
               goal TEXT NOT NULL,
               days_per_week INTEGER NOT NULL
           )"""
    )
    return conn


def save_profile(user_id: str, level: str, goal: str, days_per_week: int) -> dict:
    level = level.lower()
    if level not in LEVELS:
        raise ValueError(f"Nivel inválido. Usa uno de: {', '.join(sorted(LEVELS))}")
    if not 1 <= days_per_week <= 7:
        raise ValueError("Los días por semana deben estar entre 1 y 7")
    with closing(_connect()) as conn, conn:
        conn.execute(
            """INSERT INTO profiles (user_id, level, goal, days_per_week) VALUES (?, ?, ?, ?)
               ON CONFLICT(user_id) DO UPDATE SET
                 level = excluded.level, goal = excluded.goal,
                 days_per_week = excluded.days_per_week""",
            (user_id, level, goal, days_per_week),
        )
    return {"user_id": user_id, "level": level, "goal": goal, "days_per_week": days_per_week}


def get_profile(user_id: str) -> dict | None:
    with closing(_connect()) as conn:
        row = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    return dict(row) if row else None
