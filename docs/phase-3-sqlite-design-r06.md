# SARIDPOL VISTA — PHASE 3 SQLite Persistence & Recovery Design (R06)

**Revision:** R06  
**Date:** 2026-12-12T18:59:19+07:00 (`Asia/Bangkok`)  
**Baseline Commit:** `bad2bab8349ebd9c9501d596d80899dd71123464`  
**Status:** DESIGN PROPOSAL (Documentation Only — No `.sqlite3` database or runtime module created)

---

## 1. Persistence Design Principles

1. **UTC Storage, Bangkok Display:** All timestamps stored in SQLite are UTC ISO-8601 strings (`YYYY-MM-DDTHH:MM:SS.ffffff+00:00`). Source `event_time`, `confirmation_time`, and `available_time` are stored separately from persistence `recorded_at_utc`. Conversion to `Asia/Bangkok` (`+07:00`) occurs only in UI/reports.
2. **Auditability & Mode Separation (INV-09):** `setups.mode` (`A_proactive` | `B_confirmed`) and `execution_mode` (`backtest` | `paper` | `live`) are `NOT NULL` and immutable (`CHECK` / trigger-guarded or append-only transitions).
3. **Crash Safety & Concurrency:**
   - `PRAGMA journal_mode = WAL;` (allows concurrent read-only dashboard/inspector queries without blocking writers; single-writer process model).
   - `PRAGMA synchronous = FULL;` (durability across OS crash/power loss on risk & order records).
   - `PRAGMA foreign_keys = ON;`
   - `PRAGMA busy_timeout = 5000;`
4. **Fail-Closed Startup:** If `PRAGMA integrity_check` fails or a pending schema migration fails, refuse to start (`ConfigError` / `DataIntegrityError`), preserve the corrupt file untouched, and never auto-recreate over existing state.

---

## 2. Proposed SQLite DDL (Schema Version 1)

```sql
-- 1. Schema migration tracking
CREATE TABLE IF NOT EXISTS schema_migrations (
    version         INTEGER PRIMARY KEY,
    name            TEXT NOT NULL,
    checksum_sha256 TEXT NOT NULL,
    applied_at_utc  TEXT NOT NULL
);

-- 2. Configuration snapshots (reproducibility)
CREATE TABLE IF NOT EXISTS config_snapshots (
    config_hash     TEXT PRIMARY KEY,
    schema_version  INTEGER NOT NULL,
    run_mode        TEXT NOT NULL CHECK (run_mode IN ('backtest', 'paper', 'live')),
    symbol          TEXT NOT NULL,
    payload_json    TEXT NOT NULL,
    created_at_utc  TEXT NOT NULL
);

-- 3. Market / multi-TF snapshots used for setup & decision reproducibility
CREATE TABLE IF NOT EXISTS market_snapshots (
    snapshot_id     TEXT PRIMARY KEY,
    config_hash     TEXT NOT NULL REFERENCES config_snapshots(config_hash),
    symbol          TEXT NOT NULL,
    decision_time   TEXT NOT NULL,        -- UTC bar decision timestamp
    tf_snapshots_json TEXT NOT NULL,      -- ordered JSON of (tf, input_snapshot_id, bar_close_time, available_time)
    spread_current  REAL,                 -- NULL when missing
    spread_source   TEXT NOT NULL,
    created_at_utc  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_market_snapshots_sym_time
    ON market_snapshots(symbol, decision_time);

-- 4. Setups (one immutable setup_id per lifecycle)
CREATE TABLE IF NOT EXISTS setups (
    setup_id        TEXT PRIMARY KEY,
    symbol          TEXT NOT NULL,
    entry_mode      TEXT NOT NULL CHECK (entry_mode IN ('A_proactive', 'B_confirmed')),
    execution_mode  TEXT NOT NULL CHECK (execution_mode IN ('backtest', 'paper', 'live')),
    side            TEXT NOT NULL CHECK (side IN ('buy', 'sell', 'none')),
    current_state   TEXT NOT NULL,
    config_hash     TEXT NOT NULL REFERENCES config_snapshots(config_hash),
    origin_snapshot_id TEXT NOT NULL REFERENCES market_snapshots(snapshot_id),
    parent_structure_id TEXT,
    location_zone_id TEXT,
    setup_family    TEXT,
    expires_at_bar  INTEGER,
    created_event_time TEXT NOT NULL,
    created_confirmation_time TEXT NOT NULL,
    updated_at_utc  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_setups_active
    ON setups(symbol, current_state);

-- 5. Setup state transitions (append-only lifecycle audit)
CREATE TABLE IF NOT EXISTS setup_transitions (
    transition_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    setup_id        TEXT NOT NULL REFERENCES setups(setup_id),
    from_state      TEXT NOT NULL,
    to_state        TEXT NOT NULL,
    event_time      TEXT NOT NULL,
    confirmation_time TEXT NOT NULL,
    snapshot_id     TEXT NOT NULL REFERENCES market_snapshots(snapshot_id),
    reasons_json    TEXT NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE,
    recorded_at_utc TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_setup_transitions_setup
    ON setup_transitions(setup_id, transition_id);

-- 6. Engine & Orchestrator decisions (E01..E07 snapshot records)
CREATE TABLE IF NOT EXISTS decisions (
    decision_id     TEXT PRIMARY KEY,
    setup_id        TEXT REFERENCES setups(setup_id),
    snapshot_id     TEXT NOT NULL REFERENCES market_snapshots(snapshot_id),
    engine_id       TEXT NOT NULL,
    engine_version  TEXT NOT NULL,
    valid           INTEGER NOT NULL CHECK (valid IN (0, 1)),
    verdict         TEXT NOT NULL,
    reasons_json    TEXT NOT NULL,
    payload_json    TEXT NOT NULL,
    decision_time   TEXT NOT NULL,
    recorded_at_utc TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_decisions_setup_engine
    ON decisions(setup_id, engine_id);

-- 7. Risk evaluations (Engine 08 audit)
CREATE TABLE IF NOT EXISTS risk_evaluations (
    evaluation_id   TEXT PRIMARY KEY,
    setup_id        TEXT NOT NULL REFERENCES setups(setup_id),
    intent_id       TEXT NOT NULL,
    approved        INTEGER NOT NULL CHECK (approved IN (0, 1)),
    failed_checks_json TEXT NOT NULL,
    position_size   REAL,
    risk_amount     REAL,
    limit_snapshot_json TEXT NOT NULL,
    reasons_json    TEXT NOT NULL,
    decided_at_utc  TEXT NOT NULL,
    recorded_at_utc TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_risk_eval_setup
    ON risk_evaluations(setup_id);

-- 8. Risk capacity reservations (prevents over-allocation before fill)
CREATE TABLE IF NOT EXISTS risk_reservations (
    reservation_id  TEXT PRIMARY KEY,
    setup_id        TEXT NOT NULL REFERENCES setups(setup_id),
    evaluation_id   TEXT NOT NULL REFERENCES risk_evaluations(evaluation_id),
    symbol          TEXT NOT NULL,
    reserved_size   REAL NOT NULL CHECK (reserved_size > 0),
    reserved_risk_pct REAL NOT NULL CHECK (reserved_risk_pct >= 0),
    reserved_notional_pct REAL NOT NULL CHECK (reserved_notional_pct >= 0),
    status          TEXT NOT NULL CHECK (status IN ('RESERVED', 'COMMITTED', 'RELEASED')),
    release_reason  TEXT,
    created_at_utc  TEXT NOT NULL,
    updated_at_utc  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_risk_reservations_status
    ON risk_reservations(status, symbol);

-- 9. Order / execution-intent records (future-facing for ExecutionPort / Phase 5-6)
CREATE TABLE IF NOT EXISTS order_intents (
    intent_id       TEXT PRIMARY KEY,
    setup_id        TEXT NOT NULL REFERENCES setups(setup_id),
    reservation_id  TEXT NOT NULL REFERENCES risk_reservations(reservation_id),
    client_order_id TEXT NOT NULL UNIQUE,   -- idempotency key for broker/paper submission
    broker_ticket   TEXT UNIQUE,            -- NULL until broker accepts
    symbol          TEXT NOT NULL,
    side            TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    requested_qty   REAL NOT NULL CHECK (requested_qty > 0),
    filled_qty      REAL NOT NULL DEFAULT 0.0 CHECK (filled_qty >= 0),
    entry_ref_price REAL NOT NULL,
    stop_price      REAL NOT NULL CHECK (stop_price > 0),
    target_price    REAL,
    status          TEXT NOT NULL CHECK (status IN (
                        'PENDING_SUBMIT', 'SUBMITTED', 'FILLED',
                        'PARTIALLY_FILLED', 'FAILED', 'CANCELLED', 'UNKNOWN_TIMEOUT'
                    )),
    config_hash     TEXT NOT NULL REFERENCES config_snapshots(config_hash),
    created_at_utc  TEXT NOT NULL,
    updated_at_utc  TEXT NOT NULL
);

-- 10. Positions / trade lifecycle state
CREATE TABLE IF NOT EXISTS positions (
    position_id     TEXT PRIMARY KEY,
    setup_id        TEXT NOT NULL UNIQUE REFERENCES setups(setup_id),
    intent_id       TEXT NOT NULL REFERENCES order_intents(intent_id),
    symbol          TEXT NOT NULL,
    side            TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    requested_qty   REAL NOT NULL CHECK (requested_qty > 0),
    filled_qty      REAL NOT NULL CHECK (filled_qty > 0),
    remaining_qty   REAL NOT NULL CHECK (remaining_qty >= 0),
    entry_fill_price REAL NOT NULL,
    initial_stop    REAL NOT NULL,
    active_stop     REAL NOT NULL,
    breakeven_applied INTEGER NOT NULL DEFAULT 0 CHECK (breakeven_applied IN (0, 1)),
    trailing_active INTEGER NOT NULL DEFAULT 0 CHECK (trailing_active IN (0, 1)),
    bars_held       INTEGER NOT NULL DEFAULT 0 CHECK (bars_held >= 0),
    realized_r      REAL NOT NULL DEFAULT 0.0,
    status          TEXT NOT NULL CHECK (status IN (
                        'OPEN', 'BREAKEVEN_SET', 'PARTIALLY_CLOSED', 'TRAILING', 'CLOSED'
                    )),
    opened_at_utc   TEXT NOT NULL,
    closed_at_utc   TEXT,
    updated_at_utc  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_positions_status
    ON positions(status, symbol);

-- 11. Partial close events (idempotent per position + stage)
CREATE TABLE IF NOT EXISTS partial_close_events (
    partial_id      TEXT PRIMARY KEY,
    position_id     TEXT NOT NULL REFERENCES positions(position_id),
    stage_index     INTEGER NOT NULL,
    client_order_id TEXT NOT NULL UNIQUE,
    close_qty       REAL NOT NULL CHECK (close_qty > 0),
    close_price     REAL NOT NULL,
    realized_r      REAL NOT NULL,
    executed_at_utc TEXT NOT NULL,
    UNIQUE (position_id, stage_index)
);

-- 12. Append-only audit log
CREATE TABLE IF NOT EXISTS audit_log (
    seq             INTEGER PRIMARY KEY AUTOINCREMENT,
    correlation_id  TEXT NOT NULL,
    setup_id        TEXT,
    event_type      TEXT NOT NULL,
    actor           TEXT NOT NULL,
    details_json    TEXT NOT NULL,        -- never stores secrets/credentials
    recorded_at_utc TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_log_corr
    ON audit_log(correlation_id);

-- 13. Event processing idempotency guard
CREATE TABLE IF NOT EXISTS processed_events (
    idempotency_key TEXT PRIMARY KEY,
    event_kind      TEXT NOT NULL,
    processed_at_utc TEXT NOT NULL
);
```

---

## 3. Transactions, Write Ordering & Invariants

### 3.1 Transaction Boundaries (`BEGIN IMMEDIATE ... COMMIT`)
1. **Per-Bar Orchestration Transaction:** Insert `market_snapshots` -> insert `decisions` (`E01..E07`) -> upsert `setups` + append `setup_transitions` -> append `audit_log` -> insert `processed_events`.
2. **Risk Approval + Order Intent Transaction:** Insert `risk_evaluations` -> if approved, insert `risk_reservations` (`RESERVED`) + insert `order_intents` (`PENDING_SUBMIT`) -> append `setup_transitions` (`RISK_APPROVED`) -> commit **before** calling `ExecutionPort`.
3. **Fill / Timeout / Management Transaction:** Update `order_intents` -> upsert `positions` / `partial_close_events` -> update `risk_reservations` (`COMMITTED` or `RELEASED`) -> append `setup_transitions` + `audit_log`.

### 3.2 Consistency Invariants
- No `order_intents` row can exist without a referencing `approved = 1` `risk_evaluations` row and an active `risk_reservations` row.
- Every active `setup_id` has a contiguous `setup_transitions` chain matching `setups.current_state`.
- `positions.remaining_qty + SUM(partial_close_events.close_qty) == positions.filled_qty` while position is open (`status != 'CLOSED'`).
- Duplicate delivery of the same `idempotency_key` hits `PRIMARY KEY` / `UNIQUE` constraint and returns the stored outcome without re-executing.

---

## 4. Migrations, Crash Recovery & Backup

### 4.1 Migration & Versioning Strategy
- Embed forward-only numbered SQL migrations (`0001_initial.sql`, ...) verified by SHA-256 checksum against `schema_migrations` plus `PRAGMA user_version`.
- On startup: open DB -> verify `PRAGMA integrity_check == "ok"` -> check existing migration checksums match -> apply pending migrations inside a transaction -> if any mismatch or failure occurs, roll back and raise `DataIntegrityError` (never silently drop tables).

### 4.2 Restart / Crash Recovery Queries (T11)
On startup (`STARTING -> RECONCILING`):
1. **Unresolved Orders (`UNKNOWN_TIMEOUT` / `SUBMITTED` / `PENDING_SUBMIT`):**
   ```sql
   SELECT intent_id, setup_id, client_order_id, broker_ticket, reservation_id, status
   FROM order_intents
   WHERE status IN ('PENDING_SUBMIT', 'SUBMITTED', 'UNKNOWN_TIMEOUT');
   ```
   -> Query broker/execution port by `client_order_id` or `broker_ticket`; never blind-resend!
2. **Open Local Positions (reconcile against broker/paper state):**
   ```sql
   SELECT position_id, setup_id, symbol, side, remaining_qty, active_stop, status
   FROM positions
   WHERE status != 'CLOSED';
   ```
   -> Any mismatch (position known locally but missing at broker, or vice versa) transitions system health to `DEGRADED` and logs an `audit_log` alert.
3. **Pending Active Setups (restore into `SetupOrchestrator`):**
   ```sql
   SELECT setup_id, symbol, entry_mode, current_state, expires_at_bar, origin_snapshot_id
   FROM setups
   WHERE current_state NOT IN (
       'POSITION_CLOSED', 'INVALIDATED', 'EXPIRED', 'REJECTED_BY_RISK', 'EXECUTION_FAILED', 'NO_TRADE'
   );
   ```
4. **Dangling Reservations:** Any `RESERVED` row whose `order_intents.status` is `FAILED` or `CANCELLED` is transitioned to `RELEASED` during reconciliation.

### 4.3 Backup & Export
- Safe online backup using SQLite backup API (`sqlite3.Connection.backup()`) while WAL is active, never plain file copy during open writes.
- Database files (`*.db`, `*.sqlite`, `*.sqlite3`, `var/`) remain gitignored (`.gitignore` lines 30–33, 56).
