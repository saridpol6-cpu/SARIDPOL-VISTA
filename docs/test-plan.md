# Functional Test Plan

Version 1.2 — 2026-12-12T12:44:51+07:00. Plan from PHASE 1; T01-T06 are
implemented and were executed. Cases T07-T15 are **NOT RUN** because those
engines and the backtest do not exist yet.

## 1. Test levels

| Level | Purpose | Location |
|---|---|---|
| Unit | one pure function or one engine in isolation | `tests/unit/` |
| Integration | two or more engines, data layer | `tests/integration/` |
| Regression | one test per fixed bug, never deleted | `tests/regression/` |
| End-to-end | full pipeline from bars to stored decision | `tests/e2e/` |
| Non-functional | resource, concurrency, long run | `tests/stress/` |

## 2. Fixtures and data rules

- Synthetic fixtures are built in code (deterministic, no random without seed).
- Real history is loaded from `VISTA_DATA_DIR`, never committed.
- Every fixture states its timeframe, sessions and symbol spec.
- Golden files are stored under `tests/fixtures/golden/` and are reviewed in
  the pull request that changes them.

## 3. Test categories

### T01 Market data integrity
- duplicate timestamp is rejected
- missing bar between two bars is detected
- `high < low` or `close` outside `[low, high]` is rejected
- bars are ordered by time after load
- `available_time` earlier than `close_time` is rejected

### T02 Heikin-Ashi accuracy
- formula matches the closed-form example for 5 hand-computed bars
- both seeds (`synthetic`, `raw_close`) produce documented values
- `HA_High >= max(HA_Open, HA_Close)` and `HA_Low <= min(...)` for every bar
- HA never changes when a future bar is appended (no look-ahead)
- HA price is never used as a fill price (static code rule)

### T03 VWAP / AVWAP
- session reset happens exactly at the configured session start
- zero-volume bars are skipped, not zero-filled
- AVWAP anchor is a closed bar; a future anchor is refused
- AVWAP with an invalidated anchor is dropped
- result matches a hand-computed 3-bar example

### T04 Market regime
- strong uptrend fixture gives `trend_up` with 3+ agreeing families
- flat fixture gives `range`
- gap fixture gives `abnormal` with `valid=False`
- one indicator alone cannot set a trend regime (weight guard test)
- regime output is identical when the same fixture is run twice

### T05 Structure detection
- swing high confirmed only at `i + right_bars`
- wick break produces `WICK_BREAK`, not `STRUCTURE_CONFIRMED`
- close break with `confirm_bars` gives `CLOSE_CONFIRMED`
- `HH/HL` sequence produced on a rising fixture
- invalidation rule fires and sets `INVALIDATED`
- no swing is emitted before its confirmation time

### T06 Fibonacci
- level math for up leg and down leg
- extension math for 1.272 and 1.618
- zone width respects `zone_width_max_atr`
- zone from an unconfirmed structure is not returned as active
- zone invalidation when close crosses beyond the anchor

### T07 Entry logic
- each Mode B trigger has its own test with a positive and a negative case
- each Mode A trigger has its own test with a positive and a negative case
- a trigger never fires on the forming bar
- entry mode is immutable after creation
- statistics keep modes separate

### T08 Risk calculation
- position size follows `risk_per_trade_pct`
- size is rounded to `volume_step` and clamped to min/max
- `net_rr` below `min_net_rr` is rejected
- costs (spread, slippage, commission) reduce `net_rr`
- zero risk distance is refused

### T09 Order execution (paper adapter)
- order intent without stop loss is refused
- fill event moves state to `POSITION_ACTIVE`
- broker rejection sets `EXECUTION_FAILED`
- timeout does not resend; it triggers a state query

### T10 Duplicate order protection
- same `client_order_id` twice sends one order
- same setup id twice sends one order
- retry after timeout with a known fill sends nothing
- duplicate window is respected

### T11 Restart recovery
- restart reconciles open orders with the broker state
- a position known locally but missing at the broker is reported, not ignored
- pending setups restore from SQLite with the same ids
- audit log survives restart

### T12 Backtest reproducibility
- two runs with the same data, config hash and seed give identical reports
- change of seed changes only Monte Carlo output
- walk-forward windows do not overlap the training data
- out-of-sample data is never used for parameter choice (checked by test hook)

### T13 Concurrency
- two bar events for the same symbol serialize
- a risk decision and a position update do not interleave badly
- queues are bounded and drop with a warning, never grow without limit

### T14 Resource stress
- feed 100k bars: no per-bar allocation growth
- memory stays under the configured target after warm-up
- graceful shutdown closes the database and flushes queues

### T15 Long-running reliability
- 24-hour simulated run: no memory growth above 5% after warm-up
- no unbounded log growth
- no thread or handle leak

## 4. Quality gates

| Gate | Requirement |
|---|---|
| Coverage | >= 85% line coverage on `src/saridpol_vista/core` from PHASE 2 |
| Bug fix | one regression test in the same commit |
| Determinism | reproducibility test green before any report |
| No skip | `pytest -q --strict-markers` with no `skip` in released tests |
| Honest report | test output pasted or summarized from a real run |

## 5. Commands

```bash
pytest -q
pytest -q -m "not slow"
pytest -q --cov=src/saridpol_vista --cov-report=term-missing
```

## 6. Status table (honest)

| Category | Cases designed | Implemented | Run | Result |
|---|---|---|---|---|
| T01 | 5 | 5 | 5 | PASS (duplicate, gap, bad OHLC, order, available_time) |
| T02 | 6 | 5 | 5 | PASS (static fill-price rule not implemented) |
| T03 | 5 | 7 | 7 | PASS (plus slope and out-of-session cases) |
| T04 | 5 | 5 | 5 | PASS (trend up, trend down, range, volatility expansion, abnormal) |
| T05 | 6 | 7 | 7 | PASS (confirmation time, HH/HL, BOS, failed break, wick, sweep, invalidation) |
| T06 | 5 | 8 | 8 | PASS (up/down math, extension, width cap, unconfirmed, invalidation) |
| T07 | 10 | 0 | 0 | NOT RUN |
| T08 | 5 | 0 | 0 | NOT RUN |
| T09 | 4 | 0 | 0 | NOT RUN |
| T10 | 4 | 0 | 0 | NOT RUN |
| T11 | 4 | 0 | 0 | NOT RUN |
| T12 | 4 | 0 | 0 | NOT RUN |
| T13 | 3 | 0 | 0 | NOT RUN |
| T14 | 3 | 0 | 0 | NOT RUN |
| T15 | 3 | 0 | 0 | NOT RUN |

### Audit cases (PHASE 2 remediation, `0.3.1`)

| Finding | Case | Result |
|---|---|---|
| F-01 | crypto weekday, weekend, midnight, daily reset boundary, non-midnight reset, VWAP/VAS over a weekend | PASS |
| F-02 | zone roles separated; price inside an invalidation zone is not an entry; type whitelist | PASS |
| F-03 | old HH/HL cannot confirm a mixed current sequence; BOS parent id and swing id; swing replacement; no repaint | PASS |
| F-04 | leg anchors match swings; unknown swing, wrong direction, future confirmation, stale leg rejected; sideways leg uses the newest pair; invalidated leg disables entry | PASS |
| F-05 | spread normal, spike, missing, recovery, short baseline, window, independence from ATR | PASS |
| F-06 | acceptance vs bias, component and weight exposure, invalid weight sets, trend/range/pullback/rejection scenarios | PASS |
| EMA 200 | macro trend up, unknown below 200 bars, conflict rule, filter wiring | PASS |

Total designed: 71 T-cases. Implemented: 37 T-cases plus 54 audit and regression
cases in 145 test functions.

Supporting tests outside T01-T15: 9 config-loader tests (strict keys, types,
ranges, paths, live-mode block, config hash, symbol spec), 4 indicator basics
(EMA, ATR, clamp), 3 determinism tests, 6 CLI tests, 2 PHASE 2 regression tests
(`BarStore.window` slicing, `.gitignore` hiding the data package), 10 audit
regression tests (`tests/regression/test_regression_phase2_audit.py`) and the
crypto session suite (`tests/unit/test_sessions_crypto.py`).

Last real run: 2026-12-12T13:19:43+07:00, Windows, Python 3.11.9 —
`145 passed in 1.80s`; `core/` line coverage 95% (1241/1304), all layers 91%.
