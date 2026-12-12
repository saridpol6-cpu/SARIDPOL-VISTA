# SARIDPOL VISTA — PHASE 3 Owner Decision Register (R06)

**Revision:** R06  
**Date:** 2026-12-12T18:59:19+07:00 (`Asia/Bangkok`)  
**Baseline Commit (`origin/main` before R06):** `bad2bab8349ebd9c9501d596d80899dd71123464`  
**Scope:** Disposition of R05 Open Questions and R06 Design Decisions (Design-Only)

---

## Status Legend

- **DECIDED BY EXISTING SPEC**: Answered directly by existing repository specifications (`SARIDPOL_VISTA_SPEC_V1.md`, `engine-interfaces.md`, `state-machines.md`, `formula-specification.md`, `config-schema.md`, `roadmap.md`, `test-plan.md`, `SECURITY.md`, or `configs/default.yaml`).
- **PROPOSED**: Engineering design recommendation consistent with existing invariants; safe default pending Phase 3 implementation approval.
- **OWNER DECISION REQUIRED**: Policy, risk appetite, scope boundary, or repository-governance decision that cannot be assumed without explicit owner (`saridpol6-cpu`) approval.
- **DEFERRED**: Intentionally postponed to a later phase (Phase 4/5/6) with rationale.

---

## 1. Disposition of R05 Open Questions (OQ-01 to OQ-06)

### DEC-01 (from R05 OQ-01) — Scope of `ExecutionPort` & Paper/Fake Adapter in PHASE 3 vs PHASE 5
- **Question:** `docs/roadmap.md` places Paper Trading in PHASE 5, whereas `docs/test-plan.md` requires `T09` (paper adapter), `T10` (duplicate order protection), and `T11` (restart recovery with a fake broker) as PHASE 3 exit criteria (`docs/roadmap.md` lines 65–68). What execution code belongs in PHASE 3?
- **Options & Trade-offs:**
  - *Option A:* Implement `ExecutionPort` protocol + deterministic in-memory `FakeBroker` / `PaperExecutionStub` strictly for PHASE 3 unit/integration/recovery tests (T09–T11), keeping the interactive paper runner and live-feed loop in PHASE 5.
  - *Option B:* Defer all execution ports to PHASE 5 and mark T09–T11 `NOT RUN` in PHASE 3. Violates `docs/roadmap.md` PHASE 3 exit criteria.
- **Recommended Default:** **Option A** — implement `ExecutionPort` protocol + test-only `FakeBroker` / `PaperExecutionStub` in PHASE 3; defer the continuous paper-trading runner and dashboard integration to PHASE 5.
- **Consequences:** Satisfies PHASE 3 exit criteria (`T09`–`T11`) without violating scope isolation or touching MT5/live trading.
- **Approval Required:** Yes (scope boundary clarification between Phase 3 and Phase 5).
- **Status:** **OWNER DECISION REQUIRED**
- **Evidence:** `docs/roadmap.md` lines 57–68, 88–99; `docs/test-plan.md` lines 84–100; `docs/phase-3-readiness-r05.md` §10 item 1.

### DEC-02 (from R05 OQ-02) — Engine 06 Trigger Set and Unbound Parameters
- **Question:** Should PHASE 3 implement all Mode A and Mode B triggers listed in `docs/formula-specification.md` §11 (`SPEC_V1` §5.6), and what are the exact parameter bindings for `failed_continuation`, `box_break_retest`, and `session_open`?
- **Options & Trade-offs:**
  - *Option A:* Implement all 9 documented trigger predicates as pure functions with explicit named `EntryConfig` fields (proposed defaults matching spec literals: e.g. `failed_continuation_max_body_ratio = 0.30`, `box_lookback_bars = 20`, `box_retest_tolerance_atr = 0.25`, `session_open_window_bars = 3`) and mark all numeric values as unvalidated proposals until PHASE 4.
  - *Option B:* Implement only a subset (e.g., Mode B `first_directional` and `momentum_confirm`) and defer remaining triggers. Leaves `SPEC_V1` §5.6 and `T07` incomplete.
- **Recommended Default:** **Option A** — all documented triggers implemented as isolated pure functions with config-bound thresholds, explicitly labelled `PROPOSAL` until PHASE 4 walk-forward validation.
- **Consequences:** Adds new config fields to `EntryConfig` (`config/schema.py` & `configs/default.yaml` in PHASE 3); strict loader compatibility requires updating `configs/default.yaml` in the same commit.
- **Approval Required:** Yes (confirm full trigger set and config additions vs subset).
- **Status:** **OWNER DECISION REQUIRED**
- **Evidence:** `docs/SARIDPOL_VISTA_SPEC_V1.md` §5.6; `docs/formula-specification.md` §11; `docs/config-schema.md` Entry section; `docs/phase-3-readiness-r05.md` §10 item 2.

### DEC-03 (from R05 OQ-03) — `SymbolSpec` Metadata Retention & Engine 07 Cost Precedence
- **Question:** `data/symbols.py` parses and discards `digits`, `spread`, `commission`, and `swap` from `configs/symbols/BTCUSD.yaml`. Where do Engine 07/08 obtain instrument precision and transaction costs, and what is the precedence when `MarketContext.spread` is missing?
- **Options & Trade-offs:**
  - *Option A:* Extend `SymbolSpec` (additive optional defaults for backward compatibility) to store `digits`, `spread_model`, `typical_spread_points`, `max_spread_points`, `commission_model`, `commission_value`, `swap_long_per_lot`, `swap_short_per_lot`. Cost precedence for Engine 07 `plan()`: (1) live/backtest `MarketContext.spread.current` if available, else (2) in `backtest` mode `BacktestConfig.spread_points * point_size`, else (3) fail closed in `paper`/`live` if live spread is missing (never silently assume zero spread in live/paper). Commission uses `SymbolSpec.commission` (or `BacktestConfig.commission_per_lot` in backtest). Slippage uses `ObjectiveConfig.slippage_points` / `BacktestConfig.slippage_points`.
  - *Option B:* Keep `SymbolSpec` minimal and force all cost inputs through `ObjectiveConfig` / `BacktestConfig`, ignoring `configs/symbols/*.yaml` cost fields. Creates dead fields in `BTCUSD.yaml`.
- **Recommended Default:** **Option A** — retain all declared `BTCUSD.yaml` fields in `SymbolSpec` and enforce fail-closed cost handling when dynamic spread is unavailable in non-backtest modes.
- **Consequences:** Eliminates silent data loss in `data/symbols.py`; keeps PHASE 2 callers compatible via default field values.
- **Approval Required:** Yes (confirm cost precedence and fail-closed rule when dynamic spread is absent).
- **Status:** **OWNER DECISION REQUIRED**
- **Evidence:** `src/saridpol_vista/data/symbols.py` lines 36–56, 106–118; `configs/symbols/BTCUSD.yaml`; `docs/phase-3-readiness-r05.md` §9 B-02, §10 item 3.

### DEC-04 (from R05 OQ-04) — Engine 08 Portfolio Accounting, Equity Source & Correlation Scope
- **Question:** How should Engine 08 (`authorize`) compute account equity, aggregate exposure, and correlated exposure when v1 scope is single-symbol BTCUSD (`SPEC_V1` §2, `max_open_positions: 1`)?
- **Options & Trade-offs:**
  - *Option A:* Require explicit `PortfolioState` snapshot (`equity`, `balance`, `daily_realized_pnl`, `daily_unrealized_pnl`, `daily_high_equity`, `peak_equity`, `open_positions`, `active_reservations`, `symbol_correlation_groups`) supplied by the caller/persistence layer. Fail closed (`PortfolioRiskRejected`) if `equity <= 0` or required drawdown baselines are missing. Check all 12 gates in exact `state-machines.md` §4 order; for single-symbol BTCUSD v1, correlated exposure uses a config/spec `correlation_group` (defaulting single-symbol exposure to itself so checks are deterministic and non-vacuous).
  - *Option B:* Hardcode BTCUSD single-position bypass for `aggregate_exposure_pct` and `correlated_exposure_pct`. Weakens risk supervisor reusability and leaves `RiskConfig` fields untested.
- **Recommended Default:** **Option A** — explicit `PortfolioState` contract with fail-closed validation and full 12-gate evaluation.
- **Consequences:** Ensures Engine 08 enforces all `RiskConfig` limits deterministically without inventing account balances.
- **Approval Required:** Yes (confirm `PortfolioState` equity/drawdown basis and correlation-group representation).
- **Status:** **OWNER DECISION REQUIRED**
- **Evidence:** `docs/SARIDPOL_VISTA_SPEC_V1.md` §2; `docs/state-machines.md` §4; `docs/engine-interfaces.md` §8; `configs/default.yaml` lines 117–128; `docs/phase-3-readiness-r05.md` §10 item 4.

### DEC-05 (from R05 OQ-05) — GitHub Branch Protection on `main`
- **Question:** Should GitHub branch protection / rulesets be enabled on `main` (require `test (Python 3.11)` check, block force push, block deletion, optionally require PR)?
- **Options & Trade-offs:**
  - *Option A:* Enable protection blocking force pushes & deletions and requiring `test (Python 3.11)` (with or without PR requirement depending on solo vs PR workflow).
  - *Option B:* Keep `main` unprotected (`HTTP 404` verified on `2026-12-12`) to allow direct single-maintainer commits.
- **Recommended Default:** **Option A** (at minimum: block force push, block branch deletion, require `test (Python 3.11)` status check).
- **Consequences:** Prevents accidental history loss; PR requirement would change the current direct-push workflow.
- **Approval Required:** Yes (explicit owner action required; AI must not modify repository settings automatically).
- **Status:** **OWNER DECISION REQUIRED**
- **Evidence:** `CHANGELOG.md` lines 90–96; GitHub API `branches/main/protection` -> `HTTP 404` on `2026-12-12`.

### DEC-06 (from R05 OQ-06) — Data Provider & Broker Terms of Service (`risk-register.md` R-12, R-20)
- **Question:** Are historical BTCUSD data provider terms cleared for Phase 4 backtesting (R-12) and MT5 broker terms cleared for algorithmic trading (R-20)?
- **Recommended Default:** Keep historical data external (`VISTA_DATA_DIR`, never committed) and keep live/MT5 blocked until owner confirms both terms in writing.
- **Approval Required:** Yes (legal/vendor confirmation by owner before data ingestion / Phase 6).
- **Status:** **OWNER DECISION REQUIRED** (Phase 4/6 gate; does not block pure-synthetic Phase 3 unit/integration design).
- **Evidence:** `docs/risk-register.md` R-12, R-20; `docs/license-report.md` §7 items 2–4; `research/README.md`.

---

## 2. Additional Architecture & Design Decisions (R06 Workstreams A–H)

| ID | Topic | Decision / Recommendation | Status | Source / Evidence |
|---|---|---|---|---|
| **DEC-07** | **M1 Timeframe in PHASE 3** | Keep `M1` strictly as an optional research/execution-context slot in `MarketContext`; **defer M1 live/order execution triggers** to PHASE 4/6. `SetupOrchestrator` evaluates D1 (macro), H4 (major structure), H1 (context), M15 (location), M5 (entry confirmation), and marks `M1` optional/deferred in PHASE 3 unless explicitly present for research testing. | **PROPOSED** | `SPEC_V1` §2, §6; `docs/roadmap.md` PHASE 3 vs PHASE 6 |
| **DEC-08** | **Same-Bar Stop vs Target Tie-Break** | In deterministic management/simulation when a single closed bar touches both active stop and target projection, evaluate **stop-first (conservative worst-case)** unless tick-level intrabar sequence proves target filled first. | **PROPOSED** | `docs/phase-3-data-contracts-r06.md` §4 (Workstream D) |
| **DEC-09** | **Target Selection under `target_model=structural`** | Use `LocationResult.target_zones` (1.272 / 1.618 extensions) ordered by distance from entry; if `target_model=mixed`, pair structural targets with `ObjectiveConfig.risk_multiples`; if no valid target yields `net_rr >= min_net_rr`, reject with `NO_TRADE` (`OBJECTIVE_NET_RR_TOO_LOW`). | **PROPOSED** | `docs/engine-interfaces.md` §7; `docs/config-schema.md` Objective; `configs/default.yaml` |
| **DEC-10** | **SQLite Concurrency & Durability** | Use `PRAGMA journal_mode = WAL`, `PRAGMA foreign_keys = ON`, `PRAGMA synchronous = FULL`, `PRAGMA busy_timeout = 5000`, and `BEGIN IMMEDIATE` write transactions. Store timestamps in UTC ISO-8601; convert to `Asia/Bangkok` (`+07:00`) at display/report layer only. | **PROPOSED** | `docs/phase-3-sqlite-design-r06.md`; `docs/architecture/data-flow.md` §6 |
| **DEC-11** | **Trading Invariants (Core Isolation, Closed Bars, No HA Fill, No Live Mode)** | Core Domain never imports MT5/network/DB/file-I/O; closed bars & `available_time <= decision_time` only; HA never used as fill price; `mode="live"` & `allow_live=True` blocked before PHASE 6. | **DECIDED BY EXISTING SPEC** | `SPEC_V1` §3 (INV-01..10); `config/loader.py` lines 237–242 |
| **DEC-12** | **Dependency Retention (`numpy`, `pandas`)** | **Retain** `numpy` and `pandas` in `requirements.txt` / `pyproject.toml` without modifying dependencies now: `SPEC_V1` §13 and PHASE 4 CSV/backtest/metrics require them, and keeping them avoids churn across SBOM/CI. | **PROPOSED** | `SPEC_V1` §13; `README.md` §6; `pyproject.toml` |
| **DEC-13** | **Packaging `project.license` Warning** | **Defer** updating `pyproject.toml` `project.license = { text = "Proprietary" }` to SPDX expression / `setuptools>=77` style until a deliberate dependency/packaging PR (deadline `2027-Feb-18`); no packaging edit in R06. | **DEFERRED** | `pyproject.toml` line 11; clean-clone build log `c47cd1d` |
| **DEC-14** | **Stop/Freeze Levels (`stop_level`, `freeze_level`)** | **Defer** broker `trade_stops_level` / `trade_freeze_level` enforcement to PHASE 6 MT5 adapter; in PHASE 3 Engine 07/08 enforce `entry.max_risk_atr`, `risk_distance > 0`, and `tick_size` alignment only. | **DEFERRED** | `configs/symbols/BTCUSD.yaml`; `docs/roadmap.md` PHASE 6 |
| **DEC-15** | **Single-Bar Lookback / Entry Mode Immutability** | Mode A (`A_proactive`) and Mode B (`B_confirmed`) are fixed at setup creation (`EntryCandidate.mode`) and stored separately in SQLite and statistics (`INV-09`). | **DECIDED BY EXISTING SPEC** | `SPEC_V1` §3 INV-09; `docs/state-machines.md` §6 |
