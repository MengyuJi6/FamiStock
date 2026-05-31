from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from trading_tool.models import RunLogRecord


class SQLiteRunLogger:
    def __init__(self, database_path: str) -> None:
        self.database_path = Path(database_path)
        self._initialize()

    def _initialize(self) -> None:
        with sqlite3.connect(self.database_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS run_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    action TEXT NOT NULL,
                    signal_reason TEXT NOT NULL,
                    ai_note TEXT NOT NULL,
                    order_status TEXT NOT NULL,
                    price REAL NOT NULL,
                    client_order_id TEXT NOT NULL DEFAULT '',
                    was_loss_exit INTEGER NOT NULL DEFAULT 0,
                    reconciled_status TEXT NOT NULL DEFAULT '',
                    reconciled_filled_qty INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            self._ensure_column(connection, "run_logs", "client_order_id", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(connection, "run_logs", "was_loss_exit", "INTEGER NOT NULL DEFAULT 0")
            self._ensure_column(connection, "run_logs", "reconciled_status", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(connection, "run_logs", "reconciled_filled_qty", "INTEGER NOT NULL DEFAULT 0")
            connection.commit()

    @staticmethod
    def _ensure_column(connection: sqlite3.Connection, table_name: str, column_name: str, definition: str) -> None:
        existing = {
            row[1]
            for row in connection.execute(f"PRAGMA table_info({table_name})")
        }
        if column_name not in existing:
            connection.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}")

    def log_run(self, record: RunLogRecord) -> None:
        with sqlite3.connect(self.database_path) as connection:
            connection.execute(
                """
                INSERT INTO run_logs (
                    timestamp,
                    symbol,
                    action,
                    signal_reason,
                    ai_note,
                    order_status,
                    price,
                    client_order_id,
                    was_loss_exit,
                    reconciled_status,
                    reconciled_filled_qty
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.timestamp.isoformat(),
                    record.symbol,
                    record.action,
                    record.signal_reason,
                    record.ai_note,
                    record.order_status,
                    record.price,
                    record.client_order_id,
                    int(record.was_loss_exit),
                    record.reconciled_status,
                    record.reconciled_filled_qty,
                ),
            )
            connection.commit()

    def get_last_loss_exit(self, symbol: str) -> datetime | None:
        with sqlite3.connect(self.database_path) as connection:
            row = connection.execute(
                """
                SELECT timestamp
                FROM run_logs
                WHERE symbol = ? AND was_loss_exit = 1
                ORDER BY timestamp DESC
                LIMIT 1
                """,
                (symbol,),
            ).fetchone()
        if row is None:
            return None
        return datetime.fromisoformat(row[0])
