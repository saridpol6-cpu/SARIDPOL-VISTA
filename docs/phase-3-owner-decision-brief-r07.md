# SARIDPOL VISTA — R07 Owner Decision Brief (`DEC-01` to `DEC-06`)

**Revision:** R07  
**Date:** 2026-12-12T19:17:20+07:00 (`Asia/Bangkok`)  
**Repository:** https://github.com/saridpol6-cpu/SARIDPOL-VISTA  
**Baseline Commit (`origin/main` before R07):** `05b23461b15d2ac19cf6f151cdfe9c843904b6b9`  
**Owner:** `saridpol6-cpu`  
**Scope:** Documentation & Decision Closure Brief only. No runtime code changed.

---

## Executive Summary

R06 (`05b23461b15d2ac19cf6f151cdfe9c843904b6b9`) closed the technical specifications for PHASE 3, but **six owner decisions (`DEC-01` through `DEC-06`) remain explicitly unresolved (`OWNER DECISION REQUIRED`)**. Neither R06 nor R07 contains owner approval for any of these items; recommendations are advisory safe defaults only.

- **Blocking PHASE 3 Implementation Start:** `DEC-01`, `DEC-02`, `DEC-03`, `DEC-04`
- **Blocking Repository Governance Hardening (Non-code):** `DEC-05`
- **Blocking PHASE 4 External Data / PHASE 6 Broker Use:** `DEC-06`

---

## DEC-01 — `ExecutionPort` and `FakeBroker` Boundary in PHASE 3 vs PHASE 5

- **Status:** **OWNER DECISION REQUIRED**
- **Evidence:** `docs/roadmap.md` (PHASE 3 exit criteria lines 57–68 vs PHASE 5 Paper Trading lines 88–99); `docs/test-plan.md` (T09–T11 lines 84–100); `docs/phase-3-decision-register-r06.md` (`DEC-01`).
- **Boundary Definitions:**
  1. *Risk-Approved Order Intent:* Produced by Engine 08 (`OrderIntent` + `RiskReservation`) and persisted to SQLite (`order_intents` in `PENDING_SUBMIT`).
  2. *Test-Only Fake Execution (`ExecutionPort` + `FakeBroker`):* Deterministic in-memory test double implementing `submit()`, `query_order()`, `list_open_positions()` solely for automated pytest verification of T09 (no-stop refusal, fill/reject/timeout), T10 (duplicate `client_order_id`), and T11 (restart reconciliation).
  3. *Persisted Order/Position State:* SQLite tables (`order_intents`, `positions`, `partial_close_events`) owned by Persistence Layer.
  4. *Continuous Paper Trading (PHASE 5):* Interactive replay/live-feed simulation loop, simulated slippage/fills, and dashboard controls.
  5. *Future Broker Adapter (PHASE 6):* Windows-only MetaTrader 5 integration (`allow_live=False` by default).

| Option | Code Permitted in PHASE 3 | Code Forbidden in PHASE 3 | Required Doc Edits | Trade-offs |
|---|---|---|---|---|
| **Option A (Recommended Safe Default)** | `ExecutionPort` protocol + test-only deterministic `FakeBroker` for T09–T11 | Continuous paper-trading runner, dashboard, MT5 SDK, real/demo broker orders | Clarify in `docs/roadmap.md` that T09–T11 use `FakeBroker` under `ExecutionPort` while Paper Runner stays in PHASE 5 | Meets PHASE 3 exit criteria T09–T11 cleanly without leaking into PHASE 5/6 |
| **Option B** | None (no execution interface or fake broker) | `ExecutionPort`, `FakeBroker`, T09–T11 | Must revise `docs/roadmap.md` PHASE 3 exit criteria and defer T09–T11 to PHASE 5 | Leaves duplicate-order & restart-recovery paths untested during PHASE 3 |

- **Consequences:** Approving Option A unblocks PR 3 (`SetupOrchestrator` + SQLite T09–T11 recovery tests).
- **Owner Response:** `[ ] Approve Option A (Recommended)` / `[ ] Approve Option B` / `[ ] Other: ________`

---

## DEC-02 — Engine 06 Trigger Scope & Config Parameter Bindings

- **Status:** **OWNER DECISION REQUIRED**
- **Evidence:** `docs/SARIDPOL_VISTA_SPEC_V1.md` §5.6 (lines 132–140); `docs/formula-specification.md` §11 (lines 390–413); `docs/config-schema.md` Entry section (lines 143–151); `configs/default.yaml` (lines 94–99); `docs/phase-3-data-contracts-r06.md` §3.4.

### Documented Trigger Inventory (All Numerical Thresholds Are Unvalidated Research Proposals)

| Mode | Trigger | Spec Ref | Closed-Bar Inputs & Timing | Predicate & Invalidation | Proposed Config Keys (`EntryConfig`) | Required Tests |
|---|---|---|---|---|---|---|
| `A_proactive` | `sweep_then_close_back` | `formula-spec` §11; `SPEC_V1` §5.6 | `M5`/`M15` closed bars (`E03` `SWEEP` event + `E04` `entry_eligible`) | `low[i] < swing_low` and `close[i] > swing_low`; invalid beyond sweep extreme or `max_risk_atr` | `entry.max_risk_atr` (`1.5`) | Pos/Neg + no-forming-bar (`T07`) |
| `A_proactive` | `micro_shift` | `formula-spec` §11; `SPEC_V1` §5.6 | Confirmed micro swing (`i + swing_strength` closed) | `close[i] > last_micro_high` (buy) / `< last_micro_low` (sell) within entry zone | `entry.max_risk_atr`, `structure.swing_strength` | Pos/Neg + confirmation delay (`T07`) |
| `A_proactive` | `failed_continuation` | `formula-spec` §11; `SPEC_V1` §5.6 | `M5` closed bars + `E05` `body_ratio` | Prior counter-trend break fails; current `body_ratio < failed_continuation_max_body_ratio` (`0.30` proposal) & close back inside zone | **New:** `entry.failed_continuation_max_body_ratio` (`0.30`) | Pos/Neg (`T07-01`) |
| `A_proactive` | `tight_invalidation` | `formula-spec` §11; `SPEC_V1` §5.6 | `E04` zone + `ATR` | Gate/predicate: `abs(entry - invalidation) <= entry.max_risk_atr * ATR` | `entry.max_risk_atr` (`1.5`) | Risk cap boundary (`T07`) |
| `B_confirmed` | `first_directional` | `formula-spec` §11; `SPEC_V1` §5.6 | `M5` closed bar + `E05` HA direction & `body_ratio` | HA direction flips toward trend and `body_ratio >= candle.body_ratio_threshold` (`0.45` proposal) | `candle.body_ratio_threshold` (`0.45`) | Pos/Neg + INV-08 raw fill ref (`T07-04`) |
| `B_confirmed` | `momentum_confirm` | `formula-spec` §11; `SPEC_V1` §5.6 | `M5` closed bar + `E05` `momentum` | `momentum >= entry.momentum_threshold` (`0.35` proposal; symmetrical negative for sell) | `entry.momentum_threshold` (`0.35`) | Pos/Neg (`T07`) |
| `B_confirmed` | `micro_break` | `formula-spec` §11; `SPEC_V1` §5.6 | Confirmed micro swing high/low | `close[i] > confirmed micro swing high` (buy) inside/leaving `entry_eligible` zone | `entry.max_risk_atr`, `structure.swing_strength` | Pos/Neg (`T07`) |
| `B_confirmed` | `box_break_retest` | `formula-spec` §11; `SPEC_V1` §5.6 | `M5` closed window + `ATR` | Box over `box_lookback_bars` (`20`) with width `<= box_max_atr * ATR` (`2.5`); close break then retest within `box_retest_tolerance_atr * ATR` (`0.25`) | **New:** `entry.box_lookback_bars`, `entry.box_max_atr`, `entry.box_retest_tolerance_atr` | Pos/Neg (`T07-02`) |
| `B_confirmed` | `session_open` | `formula-spec` §11; `SPEC_V1` §5.6 | Closed bars after `sessions.session_key` boundary + `MarketContext.spread` | Within `session_open_window_bars` (`3`) of session start and `spread / ATR <= risk.max_spread_atr` (`0.15`); missing spread fails closed | **New:** `entry.session_open_window_bars` (`3`); existing `risk.max_spread_atr` | Pos/Neg + missing spread fail-closed (`T07-03`) |

- **Options:**
  - *Option A (Recommended Safe Default):* Implement all 9 documented trigger predicates as pure functions with explicit `EntryConfig` fields (proposed defaults labelled `PROPOSAL — REQUIRES PHASE 4 BACKTEST`).
  - *Option B:* Implement a smaller subset (e.g., `first_directional`, `momentum_confirm`, `sweep_then_close_back`) and update `SPEC_V1` / `test-plan.md` scope explicitly.
- **Consequences:** Option A aligns with `SPEC_V1` §5.6 and adds 5 new schema fields to `EntryConfig` + `configs/default.yaml` during PHASE 3; Option B reduces PHASE 3 scope but requires spec revision.
- **Owner Response:** `[ ] Approve Option A (Recommended)` / `[ ] Approve Option B (Specify subset: ______)`

---

## DEC-03 — `SymbolSpec` Metadata Retention & Transaction-Cost Precedence

- **Status:** **OWNER DECISION REQUIRED**
- **Evidence:** `configs/symbols/BTCUSD.yaml` (lines 10–30); `src/saridpol_vista/data/symbols.py` (lines 36–56, 106–118); `src/saridpol_vista/data/models.py` (lines 152–183); `docs/phase-3-data-contracts-r06.md` §1.

### Field-by-Field Mapping (YAML → Parser → Dataclass → Consumer)

| YAML Field (`BTCUSD.yaml`) | Current Parser (`data/symbols.py`) | Current `SymbolSpec` (`data/models.py`) | R06 Proposed Target | Consumer & Risk Impact |
|---|---|---|---|---|
| `symbol`, `aliases`, `currency` | Parsed & validated | Stored | Retained unchanged | Symbol routing / currency check |
| `contract_size`, `tick_size`, `tick_value` | Parsed (`> 0` check on `contract_size`, `tick_size`; **gap:** `tick_value <= 0` not rejected yet!) | Stored | Reject `tick_value <= 0` in PHASE 3 | `value_per_price_unit` sizing in E07/E08 |
| `volume_step`, `volume_min`, `volume_max` | Parsed (`volume_step > 0`, `min <= max`; **gap:** `volume_min <= 0` not rejected yet!) | Stored | Reject `volume_min <= 0` in PHASE 3 | E07 partial close & E08 size clamping |
| `sessions` | Parsed into `Session` | Stored | Retained unchanged | E01/E02 VWAP & E08 session gate |
| `digits` (`2`) | Allowed key only — **DROPPED** | **Missing** | `digits: int \| None = None`, `point_size = 10 ** (-digits)` | Converts `spread_points` / `slippage_points` to price |
| `spread` (`model`, `typical_points`, `max_points`) | Allowed key only — **DROPPED** | **Missing** | `spread: SpreadSpec \| None = None` (static reference only) | Reference metadata; never replaces live spread |
| `commission` (`model`, `value`) | Allowed key only — **DROPPED** | **Missing** | `commission: CommissionSpec \| None = None` (needs `side` & `currency`) | E07 `net_rr` cost subtraction |
| `swap` (`long_per_lot`, `short_per_lot`) | Allowed key only — **DROPPED** | **Missing** | `swap: SwapSpec \| None = None` | Overnight holding cost tracking (deferred from pre-trade R:R if intraday) |

- **Double-Counting & Unit Risks Identified:**
  1. `configs/default.yaml` has both `objective.slippage_points` (`5`) and `backtest.slippage_points` (`5`), plus `backtest.commission_per_lot` (`0.0`) vs `BTCUSD.yaml` `commission.value` (`0.0`). Precedence must explicitly prevent adding commission or slippage twice!
  2. `point_size` (`10 ** (-digits)`) must remain distinct from `tick_size` and from `SpreadSnapshot` (which is already in price units).
- **Options:**
  - *Option A (Recommended Safe Default):* Extend `SymbolSpec` with backward-compatible optional fields (`digits`, `point_size`, `spread`, `commission`, `swap`), validate `tick_value > 0` and `volume_min > 0`, and apply strict cost precedence: **Spread** = `MarketContext.spread.current` (required, fail-closed in `paper`/`live`) or `BacktestConfig.spread_points * point_size` in `backtest` fallback; **Commission** = `BacktestConfig.commission_per_lot` in `backtest` else `SymbolSpec.commission`; **Slippage** = `BacktestConfig.slippage_points` in `backtest` else `ObjectiveConfig.slippage_points` (never both). Fail closed if `digits is None` when point conversion is required.
  - *Option B:* Keep `SymbolSpec` minimal and ignore YAML cost sections (requires removing/marking unused fields in `BTCUSD.yaml`).
- **Owner Response:** `[ ] Approve Option A (Recommended)` / `[ ] Approve Option B` / `[ ] Other: ________`

---

## DEC-04 — `PortfolioState` Accounting & Risk Gate Contracts

- **Status:** **OWNER DECISION REQUIRED**
- **Evidence:** `docs/state-machines.md` §4 (lines 168–182); `docs/engine-interfaces.md` §8 (lines 244–265); `configs/default.yaml` (lines 117–128); `docs/phase-3-data-contracts-r06.md` §5.

### Required `PortfolioState` Inputs & Authoritative Provenance

| Input Field | Authoritative Source (Future Adapter vs Persistence) | Never Fabricated Rule |
|---|---|---|
| `equity`, `balance` | Account/broker snapshot (PHASE 6) or explicit backtest/paper equity ledger (PHASE 3/4/5) | Never default to a fake constant like `10_000`; `equity <= 0` or missing fails closed |
| `daily_realized_pnl`, `daily_high_equity` | Reconstructed from persisted `positions` + daily reset boundary (`Asia/Bangkok` or configured tz) / broker daily snapshot | Reset boundary must be deterministic and explicit; missing baseline fails closed |
| `daily_unrealized_pnl` | Mark-to-market from open positions vs latest closed bar / broker equity minus balance | Never omitted when open positions exist |
| `peak_equity` | High-water mark persisted in SQLite (`max(prior_peak, equity)`) | Missing peak fails closed (`MAX_DRAWDOWN_LIMIT`) |
| `open_positions_count`, `open_exposure_pct`, `open_portfolio_risk_pct` | Reconstructed from SQLite `positions WHERE status != 'CLOSED'` reconciled with broker/fake port | Mismatch moves system to `DEGRADED` (blocks new entries) |
| `active_reservations` | SQLite `risk_reservations WHERE status = 'RESERVED'` | Prevents concurrent/duplicate over-allocation before fill |
| `correlated_exposure_pct` | Summed by config `correlation_group` (e.g., `BTCUSD` -> `"crypto_btc"`) | If correlation group unknown, treat symbol exposure conservatively or fail closed |
| `recent_order_keys`, `session_open`, `emergency_stop`, `health_state` | SQLite `order_intents`/`processed_events`, `SymbolSpec.sessions`, config/operator kill switch, system state machine | `health_state != "READY"` fails closed at Gate 1 (`RISK_EMERGENCY_STOP`) |

- **Options:**
  - *Option A (Recommended Safe Default):* Full fail-closed `PortfolioState` contract checking all 12 gates in exact `state-machines.md` §4 order with SQLite `RiskReservation` accounting and explicit `correlation_group` config.
  - *Option B:* Narrower single-symbol shortcut (`max_open_positions: 1` bypasses aggregate/correlated exposure math). Leaves `RiskConfig` fields untested and weakens safety reuse.
- **Owner Response:** `[ ] Approve Option A (Recommended)` / `[ ] Approve Option B`

---

## DEC-05 — GitHub Branch Protection & Rulesets on `main`

- **Status:** **OWNER DECISION REQUIRED**
- **Live Verification (`2026-12-12T19:17+07:00`):**
  - `gh api repos/saridpol6-cpu/SARIDPOL-VISTA/branches/main/protection` → `HTTP 404: Branch not protected`
  - `gh api repos/saridpol6-cpu/SARIDPOL-VISTA/rulesets` → `[]` (no repository rulesets configured)
- **Solo-Maintainer Recommendation:**
  1. Block force pushes on `main` (**required safety baseline**).
  2. Block branch deletion on `main` (**required safety baseline**).
  3. Require status check `test (Python 3.11)` from `.github/workflows/ci.yml` to pass.
  4. Pull-request requirement: **optional** if the owner prefers direct-push solo workflow (note: requiring PRs disables direct pushes to `main`), **recommended** once multi-contributor or Phase 3+ work begins.
- **Owner Response:** `[ ] Enable rules (No PR required, solo direct-push with CI/no-force/no-delete)` / `[ ] Enable full PR-required rules` / `[ ] Keep unprotected for now`

---

## DEC-06 — Data Provider & Broker Terms Compliance Evidence

- **Status:** **OWNER DECISION REQUIRED** (Gating PHASE 4 real historical data & PHASE 6 MT5; does **not** block PHASE 3 pure-synthetic unit/integration work)
- **Evidence:** `docs/risk-register.md` (`R-12`, `R-20`); `docs/license-report.md` §4, §7; `research/README.md`.
- **Separation:**
  - *Synthetic fixtures (code only):* Generated deterministically in `tests/`; requires no third-party data rights.
  - *Historical OHLC/tick data (PHASE 4):* External to Git (`VISTA_DATA_DIR`), governed by provider terms (`R-12`).
  - *MT5 / Broker API terms (PHASE 6):* Vendor EULA + broker algorithmic-trading rules (`R-20`).

### Compliance Evidence Checklist (To Be Completed by Owner)

| Track | Provider / Broker | Product / Data Type | Permitted Backtest / Algo Use | Storage / Retention / Redistribution Rules | Attribution / Account Type | Evidence Location | Status |
|---|---|---|---|---|---|---|---|
| Historical Data (`R-12`) | *Owner to specify* | BTCUSD OHLC / Tick | *Pending owner confirmation* | Never committed to Git (`research/README.md`) | *Pending* | *Pending* | **UNRESOLVED** |
| Broker / MT5 (`R-20`) | *Owner to specify* | MT5 Demo / Live API | *Pending owner confirmation* | Demo >= 20 trading days before live (`roadmap.md`) | *Pending* | *Pending* | **UNRESOLVED** |

- **Owner Response:** `[ ] Confirm synthetic-only scope for PHASE 3; provide R-12/R-20 evidence before PHASE 4/6` / `[ ] Attach provider/broker compliance confirmation: ________`
