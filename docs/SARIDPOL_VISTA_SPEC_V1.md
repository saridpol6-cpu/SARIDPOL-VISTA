# SARIDPOL VISTA — Specification v1

**Document ID:** SARIDPOL_VISTA_SPEC_V1
**Version:** 1.0
**Status:** Approved for PHASE 1 completion
**Created:** 2026-12-12T12:00:19+07:00 (Asia/Bangkok)
**Owner:** saridpol6-cpu
**Repository:** https://github.com/saridpol6-cpu/SARIDPOL-VISTA

---

## 1. Mission

Build an original quantitative trading system that:

1. describes why it takes or refuses a trade,
2. can be audited after the fact,
3. can be tested again with the same result,
4. passes all tests before it touches real money.

## 2. Scope

| Item | Value |
|---|---|
| Research market | BTCUSD (alias `BTCUSDm`) |
| Main timeframe | M5 |
| Execution research timeframe | M1 |
| Context timeframes | D1, H4, H1, M15 |
| Storage | SQLite (local) |
| Broker (PHASE 6) | MetaTrader 5 |
| Real-money execution | Blocked by default |

Out of scope for v1: multiple symbols in one portfolio, options, futures term
structure, machine learning models, cloud deployment, multi-user access.

## 3. Design invariants

- **INV-01** No setup comes from one indicator alone.
- **INV-02** Only closed bars confirm a state. Forming bars are display only.
- **INV-03** Every state change carries `event_time`, `confirmation_time` and a
  reason list.
- **INV-04** Every structure, zone and setup has an invalidation rule.
- **INV-05** Risk gate has the final word. It can reject any order.
- **INV-06** Core Domain does not import a broker SDK.
- **INV-07** Same input gives the same output. No hidden randomness or clock.
- **INV-08** Heikin-Ashi prices are never used as a fill price.
- **INV-09** Entry Mode is fixed when a setup is created and never changed
  later to improve backtest results.
- **INV-10** No feature is reported as working before it has a passing test.

## 4. Decision pipeline

A setup needs all eight elements. A missing element gives `WAIT` or `NO_TRADE`.

```
1 Market Regime        -> is the market tradable, and in which direction?
2 Directional Bias     -> which side has the evidence?
3 Market Value         -> is price accepted or rejected at value?
4 Structural Confirmation -> is structure confirmed, not guessed?
5 Price Location       -> is price in a valid zone?
6 Entry Trigger        -> which concrete trigger fired?
7 Risk / Reward        -> does the trade pay for its risk?
8 Execution Conditions -> is the venue usable (spread, latency, session)?
```

Gate rule:

| Missing element | Result |
|---|---|
| Regime unknown or abnormal | `WAIT` |
| Bias unclear | `WAIT` |
| Value not accepted | `WAIT` |
| Structure unconfirmed | `WAIT` |
| No valid location | `NO_TRADE` |
| No trigger | `WAIT` |
| R:R below minimum after costs | `NO_TRADE` |
| Spread or session invalid | `NO_TRADE` |
| Risk gate rejects | `REJECTED_BY_RISK` |

## 5. Engines

Full interfaces: `docs/engine-interfaces.md` and `docs/formula-specification.md`.

### 5.1 ENGINE 01 — Market Regime

- Purpose: classify trend, range, transition, volatility expansion, abnormal
  market.
- Inputs: OHLCV per timeframe, ATR, EMA stack, HA features, VWAP slope, swing
  structure, volatility statistics.
- Outputs: `regime`, `trend_direction`, `trend_strength` (0-100),
  `volatility_state`, `confidence` (0-1), `invalidation_conditions`.
- Rules: at least three evidence families must agree. One indicator cannot set
  the regime. `abnormal` blocks new setups.

### 5.2 ENGINE 02 — Market Value

- Purpose: compare price with quantitative average cost.
- Components: daily VWAP, anchored VWAP, session VWAP, VWAP slope, price
  acceptance, price rejection, distance from value, value migration.
- Key output: **Value Acceptance Score (VAS)** in `[-1, +1]`.
- VAS inputs: closed-bar count above/below VWAP, distance in ATR units, VWAP
  slope, price continuity, zone transition count.
- All weights are configurable and need out-of-sample validation.

### 5.3 ENGINE 03 — Structural Intelligence

- Detects: swing high/low, HH/HL/LH/LL, break of structure, confirmed break,
  liquidity sweep, failed breakout, structural transition, parent structure.
- State machine:
  `UNCONFIRMED -> VALUE_TRANSITION -> CLOSE_CONFIRMED -> STRUCTURE_CONFIRMED
   -> LOCATION_READY -> INVALIDATED`
- Required: explicit swing rule, no look-ahead, confirmation timestamp, wick
  break kept separate from close confirmation, invalidation rule per structure.

### 5.4 ENGINE 04 — Location Intelligence

- Components: Fibonacci retracement and extension, adaptive retracement zones,
  structural pullback zones, invalidation zone, target projection.
- Research levels: 0.382, 0.500, 0.618, 0.786, 1.272, 1.618.
- Anchors come only from confirmed structures.
- Every zone carries `zone_type`, `upper_price`, `lower_price`,
  `source_structure_id`, `creation_timestamp`, `invalidation_condition`.

### 5.5 ENGINE 05 — Candle & Momentum Intelligence

- Original Heikin-Ashi calculator with explicit first-bar seed.
- Features: direction, body ratio, upper wick ratio, lower wick ratio,
  consecutive count, body expansion, HA momentum, HA range, direction
  persistence.
- HA is a feature, not an order. HA price is never a fill price.

### 5.6 ENGINE 06 — Entry Intelligence

- **Mode A Proactive**: left-side liquidity, pullback structure, liquidity
  sweep, micro structure shift, failed continuation, tight invalidation.
- **Mode B Confirmed**: first directional candle, momentum confirmation, micro
  structure break, pullback trigger, box break, retest, session open trigger.
- Every trigger is a pure function with a unit test.
- Statistics are stored per mode. Mode is never changed after the fact.

### 5.7 ENGINE 07 — Objective & Trade Management

- Targets: (A) risk multiple 1R/2R/3R; (B) structural projection (Fib
  extension, swing projection, structure-based exit).
- Pre-trade computation: risk distance, expected reward, R:R, spread cost,
  slippage estimate, commission, remaining target distance.
- Management: stop loss, take profit, break-even, trailing stop, partial close,
  time exit, structure invalidation exit.
- Every position change writes an audit record.

### 5.8 ENGINE 08 — Portfolio Risk Supervisor

- Independent from signal and entry engines.
- Limits: risk per trade, max daily loss, daily equity drawdown, max drawdown,
  max open positions, aggregate exposure, correlated exposure, max portfolio
  risk, duplicate order protection, emergency stop, broker reconciliation,
  restart recovery.
- Highest authority: it can reject any order.

## 6. Multi-timeframe model

| Timeframe | Role |
|---|---|
| D1 | Macro market regime |
| H4 | Major structure |
| H1 | Directional context |
| M15 | Setup location |
| M5 | Entry confirmation |
| M1 | Execution trigger |

Rules:
- Higher timeframe state must be older or equal to the lower timeframe state.
- Each timeframe keeps its own `bar_close_time` and `available_time`.
- A lower timeframe may use a higher timeframe value only after that higher
  timeframe bar is closed.
- Forming bars are excluded from all confirmations.

## 7. Setup decision model

Lifecycle:

```
MARKET_SCANNING -> REGIME_IDENTIFIED -> BIAS_ESTABLISHED
-> STRUCTURE_CONFIRMED -> LOCATION_VALIDATED -> ENTRY_TRIGGERED
-> RISK_APPROVED -> ORDER_SUBMITTED -> POSITION_ACTIVE
-> POSITION_MANAGED -> POSITION_CLOSED
```

Other states: `WAIT`, `NO_TRADE`, `INVALIDATED`, `EXPIRED`,
`REJECTED_BY_RISK`, `EXECUTION_FAILED`.

One `setup_id` links context, structure, location, entry, risk decision, order,
position and final result.

## 8. Market data and symbol specifications

Read at runtime, never hardcoded: contract size, tick size, tick value, volume
step, min/max volume, trading sessions, spread, commission, swap. Alias mapping
(`BTCUSDm` -> `BTCUSD`) lives in configuration, not in code. See
`configs/symbols/BTCUSD.yaml`.

## 9. Backtest and research framework

- Historical OHLC required; tick data optional.
- Fixed or variable spread, commission, slippage, execution delay, partial fill.
- Stop loss and take profit simulation.
- Walk-forward, out-of-sample, Monte Carlo (seeded), parameter sensitivity.
- Reproducibility: same data, config and seed give identical reports.

Metrics: net profit, profit factor, expectancy, win rate, average R, max
drawdown, recovery factor, Sharpe, Sortino, MAE, MFE, average holding time,
trade frequency. Results split by entry mode and by market regime.

In-sample optimisation results are never presented as live performance.

## 10. Resource design targets

Profiles: LOW 1 vCPU / 1 GB, STANDARD 2 vCPU / 4 GB, HIGH 4 vCPU / 8 GB.

Targets: idle RAM <= 150 MB, normal load RAM <= 350 MB, peak <= 500 MB, normal
CPU average <= 30% of one vCPU, memory growth after warm-up <= 5% per hour.

These are targets, not measured results. Measurement method:
`docs/benchmark-plan.md`.

Engineering rules: bounded historical bars, incremental indicator updates, no
repeated calculation, event-driven processing, limited background tasks, no
tight polling, bounded queues, leak prevention, log volume limits, minimal
caching, graceful shutdown.

## 11. Broker integration boundary

Adapters: market data, account, order, position, symbol specification.
Requirements: connection and account checks, symbol property checks, order
pre-conditions, response handling, timeouts, retries, duplicate order
protection, restart reconciliation, idempotency layer.

A timeout is never proof that an order did not reach the broker. Every order
carries a client-side idempotency key. Timeouts trigger a state query, not a
blind resend.

## 12. User interface (PHASE 5)

Institutional-style dashboard. Panels: market regime, directional bias, market
value, structure state, active zones, entry mode, risk status, position status,
daily performance, drawdown, CPU/RAM.

Chart layers (each can be toggled): candlestick, Heikin-Ashi, VWAP/AVWAP, EMA,
swing structure, retracement zones, liquidity zones, entry/SL/TP, invalidation
level.

Explanation text is mandatory. Example reasons:
- `WAIT — Market Value ยังไม่ยืนยัน`
- `WAIT — Structural Transition ยังไม่สมบูรณ์`
- `NO TRADE — Risk/Reward ไม่ผ่านเกณฑ์`
- `BUY CANDIDATE — Structure และ Location สอดคล้อง`
- `REJECTED — Daily Risk Limit Reached`

A BUY or SELL label may never appear without an explanation.

## 13. Technology stack

Python 3.11, NumPy, Pandas, SQLite, PyYAML, pytest. FastAPI and a light web
dashboard only in PHASE 5. MetaTrader5 package only in PHASE 6 on Windows.

No extra framework is added without a written reason in `CHANGELOG.md`.

## 14. Testing requirements

Categories (details in `docs/test-plan.md`): market data integrity, HA accuracy,
VWAP/AVWAP accuracy, regime classification, structure detection, Fibonacci,
entry logic, risk calculation, order execution, duplicate order protection,
restart recovery, backtest reproducibility, concurrency, resource stress,
long-running reliability.

Every fixed bug gets a regression test. A test result is reported only after a
real run.

## 15. Phase plan

| Phase | Deliverable | Status |
|---|---|---|
| 1 | This specification and plans | COMPLETE |
| 2 | Core library with unit tests | Not started |
| 3 | Strategy engine with integration tests | Not started |
| 4 | Backtest engine, reports | Not started |
| 5 | Dashboard, paper trading | Not started |
| 6 | MT5 integration, demo validation | Not started |

PHASE 2 must not start before PHASE 1 is reviewed.

## 16. Acceptance criteria per phase

1. Code runs.
2. Automated tests pass at the stated threshold.
3. No open critical bug.
4. Documentation is complete.
5. Benchmark results are verifiable.
6. Resource report contains real data.
7. Known limitations are recorded.
8. Commit succeeds.
9. Push to the official repository succeeds.
10. README and CHANGELOG carry the new timestamp.
11. A clean machine can install from the guide.
12. No unverified test claim exists.

## 17. Reporting format

```
SARIDPOL VISTA — DEVELOPMENT REPORT

Date/Time:
Timezone: Asia/Bangkok
Phase:
Branch:
Commit:
GitHub Push: SUCCESS / FAILED / PENDING

Changes:
- ...

Files Updated:
- ...

Tests:
- PASS:
- FAIL:
- NOT RUN:

README Updated: YES / NO
CHANGELOG Updated: YES / NO

Known Issues:
- ...

Next Step:
- ...
```

## 18. Traceability

| Requirement | Documented in |
|---|---|
| Engine contracts | `docs/engine-interfaces.md` |
| State lifecycles | `docs/state-machines.md` |
| Formulas | `docs/formula-specification.md` |
| Configuration | `docs/config-schema.md`, `configs/default.yaml` |
| Test coverage | `docs/test-plan.md` |
| Resource performance | `docs/benchmark-plan.md` |
| Originality and licenses | `docs/license-report.md` |
| Schedule and exit criteria | `docs/roadmap.md` |
| Project risks | `docs/risk-register.md` |
