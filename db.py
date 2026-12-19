from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "analytics.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                sport TEXT NOT NULL,
                team_a TEXT NOT NULL,
                team_b TEXT NOT NULL,
                prob_a REAL NOT NULL,
                prob_draw REAL NOT NULL,
                prob_b REAL NOT NULL,
                suggested_outcome TEXT NOT NULL,
                actual_outcome TEXT,
                correct INTEGER,
                brier_score REAL
            )
            """
        )
        conn.commit()


def save_prediction(record: dict[str, Any]) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO predictions (
                sport, team_a, team_b, prob_a, prob_draw, prob_b, suggested_outcome
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["sport"],
                record["team_a"],
                record["team_b"],
                record["prob_a"],
                record["prob_draw"],
                record["prob_b"],
                record["suggested_outcome"],
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_predictions(sport: str | None = None) -> list[dict[str, Any]]:
    with get_connection() as conn:
        if sport and sport != "Todas":
            rows = conn.execute(
                "SELECT * FROM predictions WHERE sport = ? ORDER BY id DESC",
                (sport,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM predictions ORDER BY id DESC"
            ).fetchall()
        return [dict(row) for row in rows]


def update_actual_outcome(pred_id: int, actual_outcome: str) -> None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT prob_a, prob_draw, prob_b, suggested_outcome FROM predictions WHERE id = ?",
            (pred_id,),
        ).fetchone()
        if not row:
            return

        y_a = 1.0 if actual_outcome == "A" else 0.0
        y_d = 1.0 if actual_outcome == "DRAW" else 0.0
        y_b = 1.0 if actual_outcome == "B" else 0.0

        brier = (
            (row["prob_a"] - y_a) ** 2
            + (row["prob_draw"] - y_d) ** 2
            + (row["prob_b"] - y_b) ** 2
        ) / 3.0

        correct = 1 if row["suggested_outcome"] == actual_outcome else 0

        conn.execute(
            """
            UPDATE predictions
            SET actual_outcome = ?, correct = ?, brier_score = ?
            WHERE id = ?
            """,
            (actual_outcome, correct, round(brier, 4), pred_id),
        )
        conn.commit()
