# SARIDPOL VISTA — PHASE 3 Traceable Test Matrix (R06)

**Revision:** R06  
**Date:** 2026-12-12T18:59:19+07:00 (`Asia/Bangkok`)  
**Baseline Commit:** `bad2bab8349ebd9c9501d596d80899dd71123464`

> **STATUS NOTICE:** Every test case in this matrix is **DESIGNED — NOT IMPLEMENTED / NOT RUN**. No PHASE 3 runtime code or tests exist in the repository as of R06.

---

## 1. Traceable Future Test Cases

| Case ID | Requirement / Finding | Precondition & Input | Action | Expected Result & Pass Criterion | Status |
|---|---|---|---|---|---|
| `SYM-01` | Workstream A (`SymbolSpec` fields) | `BTCUSD.yaml` with `digits: 2`, `spread`, `commission`, `swap` | Call `parse_symbol_spec()` | `SymbolSpec` preserves `digits=2`, `point_size=0.01`, `spread`, `commission`, `swap`; existing PHASE 2 fields unchanged | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `SYM-02` | Workstream A (invalid metadata) | YAML with `digits: -1` or `tick_value: 0` or negative commission | Call `parse_symbol_spec()` | Raises `ConfigError` with field name; never infers missing values | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `SYM-03` | Workstream A (missing `digits`) | `SymbolSpec` with `digits=None` passed to Engine 07 with `slippage_points=5` | Call `objective.plan()` | Fails closed (`valid=False` or `DataIntegrityError`), never assumes `digits=2` | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `MTF-01` | Workstream B (HTF closed-bar gate) | `M5` closed at `10:05`, `H1` bar `10:00..11:00` has `forming_bar` only (`close_time=11:00 > decision_time=10:05`) | Call `SetupOrchestrator.on_bar(ctx)` | Uses prior closed `H1` (`09:00..10:00`) only; forming `H1` ignored | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `MTF-02` | Workstream B (`available_time` gate) | Closed `M15` bar with `close_time=10:15`, `available_time=10:17`, `decision_time=10:15` | Call `SetupOrchestrator.on_bar(ctx)` | Bar excluded until `decision_time >= 10:17`; no look-ahead | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `MTF-03` | Workstream B (stale TF policy) | Latest closed `H1` older than `2 * 60` min (`stale`) while `M5` arrives | Call `SetupOrchestrator.on_bar(ctx)` | Setup stays/moves to `WAIT` (`ORCH_HTF_STALE`); zero new entry triggers | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `MTF-04` | Workstream B (deterministic replay) | Identical bar sequence + config replayed twice with different wall-clock times | Compare `SetupEvent` tuples & `snapshot_id` | Bitwise-identical events, reasons, IDs, and `snapshot_id` | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T07-01` | Workstream C (`failed_continuation` Mode A) | Valid `Location.entry_eligible=True`, prior failed break, current bar `body_ratio < 0.30` | Call `entry.evaluate(..., mode="A_proactive")` | Emits `EntryCandidate` (`mode="A_proactive"`); negative case with `body_ratio >= 0.30` returns `None` | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T07-02` | Workstream C (`box_break_retest` Mode B) | 20-bar consolidation box, close break + retest within `0.25 * ATR` + bullish close | Call `entry.evaluate(..., mode="B_confirmed")` | Emits `EntryCandidate` (`mode="B_confirmed"`); negative case failing retest returns `None` | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T07-03` | Workstream C (`session_open` + missing spread) | Session reset bar window with `spread=None` in `paper` mode | Call `entry.evaluate(..., mode="B_confirmed")` | Fails closed (`candidate=None`, `ENTRY_SPREAD_REQUIRED`) | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T07-04` | Workstream C (INV-08 & INV-09) | Trigger fires on bar with HA close != raw close; attempt to mutate mode | Inspect `EntryCandidate` | `entry_price` equals raw executable reference (never HA price); `mode` frozen | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T07-05` | Workstream C (`setup_ttl_bars` expiry) | Pending setup exceeds `entry.setup_ttl_bars` (12 bars) | Advance `SetupOrchestrator` | Transitions to terminal `EXPIRED`; never triggers entry | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T08-01` | Workstream D (`Objective` `net_rr` & rounding) | `EntryCandidate` with costs reducing `net_rr` from `1.65` gross to `1.42` net (`min_net_rr=1.5`) | Call `objective.plan()` | Returns `valid=False` (`OBJECTIVE_NET_RR_TOO_LOW`) -> setup `NO_TRADE` | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T08-02` | Workstream D (partial close rounding) | `filled_qty=0.03`, `volume_step=0.01`, `volume_min=0.01`, `fraction=0.5` | Call `objective.manage()` at `1.0R` | Closes `0.01` (floored to step), leaves `0.02`; stage recorded idempotently | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T08-03` | Workstream D (sub-min remainder promotion) | `filled_qty=0.01`, `volume_min=0.01`, `fraction=0.5` | Call `objective.manage()` at `1.0R` | Either skips partial (`close_qty < volume_min`) or promotes full close if remainder `< volume_min`; zero invalid broker qty | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T08-04` | Workstream D (same-bar stop/target tie-break) | Bar `[low, high]` crosses both `active_stop` and `TP1` | Call `objective.manage()` | Evaluates stop-first (`close` at `active_stop`) deterministically | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T08-05` | Workstream D (monotonic stop guard) | `active_stop` at breakeven; trailing calc yields looser stop | Call `objective.manage()` | Keeps stricter `active_stop`; never widens risk | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T09-01` | Workstream E (Engine 08 12-gate fail-closed) | Missing `spread_price`, `equity <= 0`, `daily_loss >= limit`, or `emergency_stop=True` | Call `risk.authorize()` | `approved=False`, `position_size=None`, exact first failing check code returned | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T09-02` | Workstream E (risk reservation lifecycle) | Approved intent -> `FakeBroker` rejects / times out unfilled | Reconcile `risk_reservations` | Reservation moves `RESERVED` -> `RELEASED`; capacity restored | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T09-03` | Workstream D/E (order without stop refused) | `OrderIntent` with `stop_price <= 0` or missing | Submit to `ExecutionPort` / Risk Gate | Rejected (`approved=False` / `RiskBlocked`) before reaching broker port | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T10-01` | Workstream E/F (duplicate `client_order_id`) | Two identical `OrderIntent` submissions or duplicate `SetupEvent` | Submit twice through Orchestrator + SQLite | Only 1 `order_intents` row created; second hits unique constraint / idempotency guard | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T10-02` | Workstream E/F (timeout + state query) | `FakeBroker` raises timeout on submit after recording fill internally | Trigger timeout recovery | Queries broker state, finds fill, transitions `POSITION_ACTIVE`, never sends second order | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `T11-01` | Workstream F (SQLite crash recovery) | Active setup + `OPEN` position + `UNKNOWN_TIMEOUT` order written to SQLite; simulated restart | Instantiate fresh `SetupOrchestrator` & call `recover()` | Restores exact `setup_id`s, reconciles open order/position with `FakeBroker`, preserves audit log | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `SQL-01` | Workstream F (migrations & integrity fail-closed) | Corrupted SQLite file or mismatched migration checksum | Initialize persistence store | Raises `DataIntegrityError`; refuses to start or overwrite DB | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `ARCH-01` | Workstream G (import boundary isolation) | AST inspection of all modules under `src/saridpol_vista/core/` | Run `tests/unit/test_architecture.py` | Zero imports of `MetaTrader5`, `sqlite3`, `yaml`, `saridpol_vista.{data,config,store,execution,persistence}` inside `core/` | DESIGNED — NOT IMPLEMENTED / NOT RUN |
| `LOG-01` | Workstream G (logging secret redaction) | Log event payload containing `MT5_PASSWORD`, `gho_...`, or `Authorization` key | Pass through structured logger redactor | Sensitive values replaced with `[REDACTED]`; correlation ID & UTC timestamp preserved | DESIGNED — NOT IMPLEMENTED / NOT RUN |
