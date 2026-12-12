"""Minimal SQLite persistence store for PHASE 3 vertical slice & recovery.

Follows docs/phase-3-sqlite-design-r06.md: WAL mode, synchronous=FULL,
foreign_keys=ON, UTC ISO-8601 timestamps, persist-before-submit, and
idempotent client_order_id handling.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..errors import DataIntegrityError

SCHEMA_VERSION = 1

_DDL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version         INTEGER PRIMARY KEY,
    name            TEXT NOT NULL,
    applied_at_utc  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS order_intents (
    intent_id        TEXT PRIMARY KEY,
    setup_id         TEXT NOT NULL,
    reservation_id   TEXT NOT NULL,
    client_order_id  TEXT NOT NULL UNIQUE,
    broker_ticket    TEXT UNIQUE,
    symbol           TEXT NOT NULL,
    side             TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    requested_qty    REAL NOT NULL CHECK (requested_qty > 0),
    filled_qty       REAL NOT NULL DEFAULT 0.0 CHECK (filled_qty >= 0),
    entry_ref_price  REAL NOT NULL,
    stop_price       REAL NOT NULL CHECK (stop_price > 0),
    target_price     REAL,
    status           TEXT NOT NULL,
    config_hash      TEXT NOT NULL,
    created_at_utc   TEXT NOT NULL,
    updated_at_utc   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS risk_reservations (
    reservation_id   TEXT PRIMARY KEY,
    setup_id         TEXT NOT NULL,
    symbol           TEXT NOT NULL,
    reserved_size    REAL NOT NULL CHECK (reserved_size > 0),
    reserved_risk_amt REAL NOT NULL CHECK (reserved_risk_amt >= 0),
    status           TEXT NOT NULL CHECK (status IN ('RESERVED', 'COMMITTED', 'RELEASED')),
    release_reason   TEXT,
    created_at_utc   TEXT NOT NULL,
    updated_at_utc   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    seq              INTEGER PRIMARY KEY AUTOINCREMENT,
    correlation_id   TEXT NOT NULL,
    setup_id         TEXT,
    event_type       TEXT NOT NULL,
    details_json     TEXT NOT NULL,
    recorded_at_utc  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS processed_events (
    idempotency_key  TEXT PRIMARY KEY,
    event_kind       TEXT NOT NULL,
    processed_at_utc TEXT NOT NULL
);
"""


def _utc_now(ts: datetime | None = None) -> str:
    dt = ts or datetime.now(timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


class SQLiteOrderStore:
    """Thread-safe-by-transaction SQLite store for OrderIntent & reservations."""

    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        self._conn = sqlite3.connect(self.path, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON;")
        self._conn.execute("PRAGMA busy_timeout = 5000;")
        if self.path != ":memory:":
            self._conn.execute("PRAGMA journal_mode = WAL;")
            self._conn.execute("PRAGMA synchronous = FULL;")
        self._verify_and_migrate()

    def _verify_and_migrate(self) -> None:
        check = self._conn.execute("PRAGMA integrity_check;").fetchone()
        if check is None or check[0] != "ok":
            raise DataIntegrityError(f"SQLite integrity check failed: {check}")
        self._conn.executescript(_DDL)
        existing = self._conn.execute(
            "SELECT version FROM schema_migrations WHERE version = ?", (SCHEMA_VERSION,)
        ).fetchone()
        if existing is None:
            self._conn.execute(
                "INSERT INTO schema_migrations (version, name, applied_at_utc) VALUES (?, ?, ?)",
                (SCHEMA_VERSION, "r08_vertical_slice_initial", _utc_now()),
            )

    def persist_approved_intent(
        self,
        *,
        intent_id: str,
        setup_id: str,
        reservation_id: str,
        client_order_id: str,
        symbol: str,
        side: str,
        quantity: float,
        risk_amount: float,
        entry_ref_price: float,
        stop_price: float,
        target_price: float | None,
        config_hash: str,
        event_time: datetime,
    ) -> bool:
        """Persist reservation + OrderIntent BEFORE calling ExecutionPort.

        Returns True when newly inserted, False if client_order_id already existed.
        """
        ts = _utc_now(event_time)
        self._conn.execute("BEGIN IMMEDIATE;")
        try:
            seen = self._conn.execute(
                "SELECT intent_id FROM order_intents WHERE client_order_id = ?",
                (client_order_id,),
            ).fetchone()
            if seen is not None:
                self._conn.execute("COMMIT;")
                return False

            self._conn.execute(
                """
                INSERT INTO risk_reservations (
                    reservation_id, setup_id, symbol, reserved_size, reserved_risk_amt,
                    status, release_reason, created_at_utc, updated_at_utc
                ) VALUES (?, ?, ?, ?, ?, 'RESERVED', NULL, ?, ?)
                """,
                (reservation_id, setup_id, symbol, quantity, risk_amount, ts, ts),
            )
            self._conn.execute(
                """
                INSERT INTO order_intents (
                    intent_id, setup_id, reservation_id, client_order_id, broker_ticket,
                    symbol, side, requested_qty, filled_qty, entry_ref_price, stop_price,
                    target_price, status, config_hash, created_at_utc, updated_at_utc
                ) VALUES (?, ?, ?, ?, NULL, ?, ?, ?, 0.0, ?, ?, ?, 'PENDING_SUBMIT', ?, ?, ?)
                """,
                (
                    intent_id,
                    setup_id,
                    reservation_id,
                    client_order_id,
                    symbol,
                    side,
                    quantity,
                    entry_ref_price,
                    stop_price,
                    target_price,
                    config_hash,
                    ts,
                    ts,
                ),
            )
            self._conn.execute(
                "INSERT INTO processed_events (idempotency_key, event_kind, processed_at_utc) VALUES (?, ?, ?)",
                (client_order_id, "order_intent", ts),
            )
            self._conn.execute(
                "INSERT INTO audit_log (correlation_id, setup_id, event_type, details_json, recorded_at_utc) VALUES (?, ?, ?, ?, ?)",
                (
                    client_order_id,
                    setup_id,
                    "ORDER_INTENT_PERSISTED",
                    json.dumps({"symbol": symbol, "side": side, "qty": quantity, "stop": stop_price}),
                    ts,
                ),
            )
            self._conn.execute("COMMIT;")
            return True
        except Exception:
            self._conn.execute("ROLLBACK;")
            raise

    def update_order_outcome(
        self,
        *,
        client_order_id: str,
        status: str,
        broker_ticket: str | None,
        filled_qty: float,
        reservation_status: str,
        reason: str,
        event_time: datetime,
    ) -> None:
        ts = _utc_now(event_time)
        self._conn.execute("BEGIN IMMEDIATE;")
        try:
            row = self._conn.execute(
                "SELECT setup_id, reservation_id FROM order_intents WHERE client_order_id = ?",
                (client_order_id,),
            ).fetchone()
            if row is None:
                raise DataIntegrityError(f"unknown client_order_id: {client_order_id}")
            self._conn.execute(
                """
                UPDATE order_intents
                SET status = ?, broker_ticket = ?, filled_qty = ?, updated_at_utc = ?
                WHERE client_order_id = ?
                """,
                (status, broker_ticket, filled_qty, ts, client_order_id),
            )
            self._conn.execute(
                """
                UPDATE risk_reservations
                SET status = ?, release_reason = ?, updated_at_utc = ?
                WHERE reservation_id = ?
                """,
                (
                    reservation_status,
                    reason if reservation_status == "RELEASED" else None,
                    ts,
                    row["reservation_id"],
                ),
            )
            self._conn.execute(
                "INSERT INTO audit_log (correlation_id, setup_id, event_type, details_json, recorded_at_utc) VALUES (?, ?, ?, ?, ?)",
                (
                    client_order_id,
                    row["setup_id"],
                    f"ORDER_{status}",
                    json.dumps({"ticket": broker_ticket, "filled_qty": filled_qty, "reason": reason}),
                    ts,
                ),
            )
            self._conn.execute("COMMIT;")
        except Exception:
            self._conn.execute("ROLLBACK;")
            raise

    def list_unresolved_orders(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            """
            SELECT intent_id, setup_id, reservation_id, client_order_id, broker_ticket,
                   symbol, side, requested_qty, filled_qty, status
            FROM order_intents
            WHERE status IN ('PENDING_SUBMIT', 'SUBMITTED', 'UNKNOWN_TIMEOUT')
            ORDER BY created_at_utc ASC
            """
        ).fetchall()
        return [dict(r) for r in rows]

    def get_order(self, client_order_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM order_intents WHERE client_order_id = ?", (client_order_id,)
        ).fetchone()
        return dict(row) if row is not None else None

    def get_reservation(self, reservation_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM risk_reservations WHERE reservation_id = ?", (reservation_id,)
        ).fetchone()
        return dict(row) if row is not None else None

    def audit_entries(self) -> list[dict[str, Any]]:
        rows = self._conn.execute("SELECT * FROM audit_log ORDER BY seq ASC").fetchall()
        return [dict(r) for r in rows]

    def close(self) -> None:
        self._conn.close()
