# SARIDPOL VISTA — PHASE 3 Pre-Implementation Design (R06)

**Revision:** R06  
**Date:** 2026-12-12T18:59:19+07:00 (`Asia/Bangkok`)  
**Repository:** https://github.com/saridpol6-cpu/SARIDPOL-VISTA  
**Baseline Commit (`origin/main` before R06):** `bad2bab8349ebd9c9501d596d80899dd71123464`  
**Package Version:** `0.3.1` (PHASE 2 complete; PHASE 3 NOT STARTED)  
**Task Scope:** Pre-implementation design & contract closure only. Zero runtime code or dependency changes.  
**R06 Verdict:** **CONDITIONAL DESIGN READY**

---

## 1. Mission & Design Scope

This R06 design package closes the architectural, contract, formula, persistence, and governance gaps surfaced by the R05 Readiness Audit (`docs/phase-3-readiness-r05.md`) prior to writing runtime code for **Engine 06**, **Engine 07**, **Engine 08**, **`SetupOrchestrator`**, or **SQLite persistence**.

Supporting R06 design documents:
- Data Contracts (Workstreams A–E): [docs/phase-3-data-contracts-r06.md](phase-3-data-contracts-r06.md)
- SQLite Persistence & Recovery DDL (Workstream F): [docs/phase-3-sqlite-design-r06.md](phase-3-sqlite-design-r06.md)
- Traceable Future Test Matrix (Workstream H): [docs/phase-3-test-matrix-r06.md](phase-3-test-matrix-r06.md)
- Owner Decision Register: [docs/phase-3-decision-register-r06.md](phase-3-decision-register-r06.md)
- Handover Addendum: [docs/handover-r06.md](handover-r06.md)

---

## 2. Disposition of R05 Findings (Workstreams A–G)

| R05 Finding / Item | Disposition in R06 | Deliverable Reference |
|---|---|---|
| **B-01** Missing SQLite persistence & recovery schema | **DESIGNED** — 13-table normalized DDL (`schema_migrations`, `config_snapshots`, `market_snapshots`, `setups`, `setup_transitions`, `decisions`, `risk_evaluations`, `risk_reservations`, `order_intents`, `positions`, `partial_close_events`, `audit_log`, `processed_events`), WAL mode, crash-recovery queries, fail-closed integrity checks. | [phase-3-sqlite-design-r06.md](phase-3-sqlite-design-r06.md) |
| **B-02** `SymbolSpec` drops `digits`, `spread`, `commission`, `swap` | **DESIGNED** — Backward-compatible extension (`SpreadSpec`, `CommissionSpec`, `SwapSpec`, `digits`, `point_size`) + fail-closed missing-precision rules; cost precedence awaits owner sign-off (`DEC-03`). | [phase-3-data-contracts-r06.md](phase-3-data-contracts-r06.md) §1 |
| **B-03** Engine 06/07 formula & state-transition ambiguities | **DESIGNED** — Config-bound trigger parameters (`failed_continuation`, `box_break_retest`, `session_open`), `net_rr` cost conversion, `volume_step` partial-close rounding, monotonic stop guard, same-bar stop-first tie-break (`DEC-02`, `DEC-08`, `DEC-09`). | [phase-3-data-contracts-r06.md](phase-3-data-contracts-r06.md) §3–4 |
| **B-04** Missing 6-TF `SetupOrchestrator` rules | **DESIGNED** — Exact D1/H4/H1/M15/M5/M1 role table, higher-TF closed-bar/`available_time` gate, stale-data policy, recompute triggers, deterministic `OrchestratorSnapshot` & `idempotency_key` (`DEC-07`). | [phase-3-data-contracts-r06.md](phase-3-data-contracts-r06.md) §2 |
| **Debt 1** Missing `tests/unit/test_architecture.py` | **SPECIFIED** (see §4.1 below; not implemented in R06). | This document §4.1 & `ARCH-01` |
| **Debt 2** Absent runtime logging module | **SPECIFIED** (see §4.2 below; not implemented in R06). | This document §4.2 & `LOG-01` |
| **Debt 3** Stale `ARCHITECTURE.md` §6 | **FIXED** — Updated `ARCHITECTURE.md` to distinguish Implemented (PHASE 2), Designed (R06), and Planned (PHASE 4–6). | [ARCHITECTURE.md](../ARCHITECTURE.md) |
| **Debt 4** Unused `numpy` / `pandas` dependencies | **RECORDED** (`DEC-12`: retain without dependency churn; needed for PHASE 4 backtesting/metrics). | [phase-3-decision-register-r06.md](phase-3-decision-register-r06.md) |
| **Debt 5** `pyproject.toml` `project.license` deprecation (`2027-Feb-18`) | **DEFERRED** (`DEC-13`: defer to deliberate packaging PR; no packaging edits in R06). | [phase-3-decision-register-r06.md](phase-3-decision-register-r06.md) |
| **Debt 6** GitHub branch protection on `main` | **RE-CHECKED (`2026-12-12`)**: `HTTP 404: Branch not protected`. Owner decision required (`DEC-05`). | [phase-3-decision-register-r06.md](phase-3-decision-register-r06.md) |

---

## 3. Integrated PHASE 3 Pipeline & Data Flow

```text
Closed M5 Bar (plus closed D1/H4/H1/M15 views, available_time <= decision_time)
   │
   ▼
BarStore & Sequence Validator ──(gap / bad bar)──► DataIntegrityError (block symbol)
   │
   ▼
Core Intelligence (PHASE 2, immutable)
   ├── E01 Regime (H1 context, D1 macro EMA200, spread anomaly)
   ├── E02 Value  (M5 / H1 VAS, acceptance, directional bias)
   ├── E03 Structure (M15 / H4 swings, BOS/CHOCH, parent_leg)
   ├── E04 Location  (M15 entry/target/invalidation zones, entry_eligible)
   └── E05 Candle    (M5 HA features, momentum, persistence; no fill price)
   │
   ▼
SetupOrchestrator (Strategy Layer, deterministic replay clock)
   ├── Checks HTF alignment + staleness; creates/updates setup_id in SQLite
   ├── E06 Entry Intelligence (Mode A or Mode B pure trigger -> EntryCandidate)
   ├── E07 Objective.plan() (initial_stop, targets, costs, net_rr >= min_net_rr)
   │      └── fails R:R -> NO_TRADE
   ├── E08 RiskSupervisor.authorize() (12-gate fail-closed + RiskReservation)
   │      └── fails any gate -> REJECTED_BY_RISK (never bypassed)
   └── Commits RISK_APPROVED + order_intent -> ExecutionPort (FakeBroker in PH3 test)
```

---

## 4. Workstream G — Architecture Guard & Structured Logging Specs (Design-Only)

### 4.1 Mechanical Architecture Test Specification (`tests/unit/test_architecture.py` — NOT YET IMPLEMENTED)
When implemented in the first PHASE 3 PR, `test_architecture.py` must parse all `.py` files under `src/saridpol_vista/` via Python's `ast` module and assert:
1. **`core/` isolation:** Modules under `src/saridpol_vista/core/` may import only Python stdlib, typing/dataclasses/math/statistics/hashlib/datetime, `saridpol_vista.errors`, `saridpol_vista.timeutil`, and sibling `saridpol_vista.core.*`. They must **never** import `saridpol_vista.{data,config,store,strategy,risk,execution,persistence,api,presentation}`, `MetaTrader5`, `sqlite3`, `yaml`, `fastapi`, `urllib`, `requests`, or `socket`.
2. **Downward-only dependencies:**
   - `data/` and `store/` never import `core.engines`, `strategy`, `risk`, `execution`, or `MetaTrader5`.
   - `strategy/` never imports `execution` concrete adapters (`mt5`) or `presentation`.
   - `risk/` never imports `execution` concrete adapters or `presentation`.
3. **Zero broker dependency in PHASE 2/3:** No file under `src/saridpol_vista/` imports `MetaTrader5` until PHASE 6.
4. **No wall-clock inside `core/`:** AST scan confirms `datetime.now`, `datetime.utcnow`, `time.time` never appear inside `src/saridpol_vista/core/`.

### 4.2 Runtime Logging Specification (Design-Only)
When implemented (consumed by `LoggingConfig`: `level`, `max_file_mb`, `rotate_count`, `console`), the logger module (`src/saridpol_vista/logging_setup.py`) must satisfy:
- **Format:** Structured JSON lines (`timestamp_utc`, `timestamp_bkk`, `level`, `logger`, `correlation_id`, `setup_id`, `symbol`, `event_code`, `message`, `extra`).
- **Rotation & Bounds:** `RotatingFileHandler` bounded by `logging.max_file_mb * 1024 * 1024` and `logging.rotate_count` into `./logs/` (gitignored).
- **Mandatory Redaction Filter:** A `logging.Filter` masks any key matching `(?i)(password|passwd|secret|token|api_key|authorization|mt5_login)` and strips regex patterns `gh[pousr]_[A-Za-z0-9]+`, `sk-[A-Za-z0-9]+` with `"[REDACTED]"` before formatting.
- **Failure Behaviour:** If log directory creation or file write fails, emit a single structured stderr error and degrade cleanly without corrupting SQLite or bypassing risk checks.

---

## 5. Assumptions, Open Issues & Implementation Gates

### Explicit Assumptions (Requiring Validation in PHASE 4)
- All numeric thresholds added for Engine 06/07 (`failed_continuation_max_body_ratio=0.30`, `box_lookback_bars=20`, `box_max_atr=2.5`, `box_retest_tolerance_atr=0.25`, `session_open_window_bars=3`) are **unvalidated research proposals** (`PROPOSAL`), not tuned or claimed profitable.
- Single-symbol `BTCUSD` remains the v1 target (`SPEC_V1` §2); multi-symbol correlation logic uses an explicit config field so Engine 08 remains non-vacuous.

### Mandatory Gates Before Writing PHASE 3 Runtime Code
1. **Owner Sign-Off on `OWNER DECISION REQUIRED` Items (`DEC-01`..`DEC-06`):** Obtain explicit answers in [phase-3-decision-register-r06.md](phase-3-decision-register-r06.md).
2. **PR 1 (Foundation & Guards):** Implement `tests/unit/test_architecture.py`, `SymbolSpec` extensions + tests (`SYM-01`..`SYM-03`), `errors.py` PHASE 3 exceptions (`BrokerTimeout`, `BrokerRejection`, `RiskBlocked`), and runtime logging + redaction tests (`LOG-01`).
3. **PR 2 (Engines 06–08 Core):** Implement pure-function triggers + `entry.py` (`T07-*`), `objective.py` (`T08-*`), and `risk/supervisor.py` (`T09-*`).
4. **PR 3 (SQLite & `SetupOrchestrator`):** Implement `persistence/` migrations (`SQL-01`), `SetupOrchestrator`, `ExecutionPort` + `FakeBroker` test double (`T10-*`, `T11-*`), keeping live trading disabled (`ConfigError`).

---

## 6. R06 Final Design Verdict

**Verdict: CONDITIONAL DESIGN READY**

- **Rationale:** All R05 architectural, metadata, multi-timeframe, Engine 06/07/08, SQLite persistence, logging, architecture-guard, and test-matrix gaps now have coherent, traceable, fail-closed specifications compatible with PHASE 2 (`0.3.1`). However, runtime PHASE 3 implementation cannot proceed until the project owner resolves the **6 `OWNER DECISION REQUIRED` items (`DEC-01`–`DEC-06`)** recorded in [phase-3-decision-register-r06.md](phase-3-decision-register-r06.md) (especially T09–T11 execution-stub boundary `DEC-01`, `SymbolSpec` cost precedence `DEC-03`, and Engine 08 equity/correlation inputs `DEC-04`).
- **PHASE 3 has NOT started.** No runtime source code, test, dependency, or execution default changed in R06.
