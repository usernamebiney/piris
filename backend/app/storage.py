from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Optional

from .config import settings
from .models import ScanStateResponse


class ScanStore:
    def __init__(self, db_path: Path = settings.DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scans (
                    scan_id TEXT PRIMARY KEY,
                    target_url TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    payload TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save(self, state: ScanStateResponse) -> None:
        payload = state.model_dump_json()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO scans (scan_id, target_url, payload)
                VALUES (?, ?, ?)
                ON CONFLICT(scan_id) DO UPDATE SET payload = excluded.payload
                """,
                (state.scan_id, state.target_url, payload),
            )
            conn.commit()

    def get(self, scan_id: str) -> Optional[ScanStateResponse]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM scans WHERE scan_id = ?", (scan_id,)
            ).fetchone()
        if not row:
            return None
        return ScanStateResponse.model_validate_json(row[0])

    def list_recent(self, limit: int = 10) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT payload FROM scans ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        results = []
        for (raw,) in rows:
            data = json.loads(raw)
            report = data.get("report") or {}
            scores = report.get("scores") or {}
            results.append(
                {
                    "scan_id": data["scan_id"],
                    "target_url": data["target_url"],
                    "status": data["status"],
                    "overall_risk_score": scores.get("overall_risk_score"),
                    "risk_rating": scores.get("risk_rating"),
                }
            )
        return results
