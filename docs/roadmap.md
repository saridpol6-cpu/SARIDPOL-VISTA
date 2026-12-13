# Development Roadmap

Version 1.3 — 2026-12-13T17:54:35+07:00 — Aligned with R09 MT5 Strategy
Tester prototype validation (`docs/r09-strategy-tester-report.md`).

**Final Product Objective:** A working, MetaEditor-compiled **MetaTrader 5
Expert Advisor (`.mq5` / `.ex5`)** capable of executing, modifying, and closing
trades through MT5 under strict risk safeguards and explicit owner authorization.
Python research libraries, CLI, and dashboards are supporting layers—not the final
product. **Milestones A–E** prioritize reaching an **MT5 Strategy Tester**
prototype early without waiting for Dashboard or optional features.

Each phase ends only when its exit criteria pass and the work is pushed to the
official repository. PHASE 2 does not start before PHASE 1 is reviewed.

| Milestone | Deliverable | Status | Blocking Decision |
|---|---|---|---|
| A — Decision Closure | Close `DEC-01`–`DEC-04` (all approved Option A in R08) | **PASS** | None (`DEC-01`–`DEC-04` approved) |
| B — Executable Vertical Slice | Closed bars → E01–E05 → E06 (9 triggers) → E07 → E08 (12 gates) → SQLite → `FakeBroker` (`170 passed`) | **PASS (R08 synthetic)** | None (provisional thresholds need PH4 backtest) |
| C — MT5 Test EA Prototype | `mt5/Experts/SARIDPOL_VISTA_R08.mq5` compiled via MetaEditor64 `5.0.0.6380` + Strategy Tester 30D/90D (`BTCUSDm`, `M5`, `0` errors, `0` trades) | **PASS (R09 headless Tester; live chart attach NOT RUN)** | `R09-F01` default spread calibration |
| D — Strategy Tester & Demo | Bridged E01–E08 Strategy Tester reports + Demo forward test (>= 20 trading days) | **NOT STARTED** | Python↔MT5 bridge + `DEC-06` (for external/live terms) |
| E — Controlled Live Gate | Opt-in live config, risk limits, emergency stop, owner sign-off | **NOT STARTED** | Explicit owner authorization + `DEC-06` |

---

## PHASE 1 — Research & Specification — **COMPLETE (2026-12-12)**

Deliverables:

- `docs/SARIDPOL_VISTA_SPEC_V1.md`
- `docs/architecture/components.md` (component diagram)
- `docs/architecture/data-flow.md` (data flow diagram)
- `docs/engine-interfaces.md`
- `docs/state-machines.md`
- `docs/formula-specification.md`
- `docs/config-schema.md` and `configs/default.yaml`
- `docs/test-plan.md`
- `docs/benchmark-plan.md`
- `docs/license-report.md`
- `docs/roadmap.md`, `docs/risk-register.md`
- `README.md`, `CHANGELOG.md`, `LICENSE`, `NOTICE`

Exit criteria: documents reviewed by the owner; repository committed and pushed.

---

## PHASE 2 — Core Intelligence — **COMPLETE (2026-12-12)**

Scope, in order:

1. [DONE] Package skeleton `src/saridpol_vista/` with layers: `core/`, `data/`,
   `config/`, `store/`.
2. [DONE] Config loader with strict validation and config hash.
3. [DONE] `Bar` validation and bar store (closed bars only).
4. [DONE] Indicator Core: ATR, EMA (incremental), VWAP, AVWAP, HA.
5. [DONE] Engine 05 Candle & Momentum.
6. [DONE] Engine 02 Market Value (VAS).
7. [DONE] Engine 03 Structural Intelligence (state machine).
8. [DONE] Engine 01 Market Regime.
9. [DONE] Engine 04 Location Intelligence.

Exit criteria — all met on 2026-12-12:

- [x] Tests T01-T06 implemented and passing: 91 passed in 0.42s.
- [x] Coverage >= 85% on `core/`: 95.8% (1019/1064 statements).
- [x] Determinism test green: every engine returns equal results on a second
  call and ignores bars that arrive after the decision time.
- [x] Fresh-clone install test recorded in `docs/dev-environment.md`.
- [x] README status updated and pushed.

---

## PHASE 3 — Entry & Risk — **IN PROGRESS (R08 vertical slice delivered)**

Scope: Engine 06 (Mode A and Mode B), Engine 07 (objective and trade
management), Engine 08 (risk supervisor), Setup Orchestrator, SQLite
persistence and audit log.

Exit criteria:

- Tests T07-T11 passing.
- Every trigger is a pure function with a unit test.
- Duplicate order and restart recovery tested with a fake broker.
- Pushed.

---

## PHASE 4 — Backtest & Validation

Scope: CSV loader, replay clock, simulated executor (spread, slippage, delay,
partial fill), metrics, walk-forward, out-of-sample, Monte Carlo (seeded),
benchmark harness.

Exit criteria:

- Tests T12-T15 passing.
- Reproducibility test green on two runs.
- Benchmark report for at least the STANDARD profile with real numbers.
- Research report states results per entry mode and per regime.
- Pushed.

---

## PHASE 5 — Dashboard & Paper Trading

Scope: local web dashboard (127.0.0.1 only), chart layers, mandatory
explanation text, paper executor, position tracking, audit viewer.

Exit criteria:

- Every BUY/SELL label shows a reason.
- Chart layers can be toggled.
- Paper run recorded with a screenshot and a log excerpt.
- Pushed.

---

## PHASE 6 — MT5 Integration

Scope: market data, account, order, position and symbol-spec adapters;
idempotency layer; reconciliation; risk gate wiring; demo validation.

Exit criteria:

- Demo account validation for at least 20 trading days.
- Timeout and reconnect scenarios tested.
- Live mode remains blocked by default and needs an explicit owner approval.
- Security review complete. Pushed.

---

## Milestone summary

| Phase | Status | Confidence |
|---|---|---|
| 1 Specification | COMPLETE | high |
| 2 Core intelligence | COMPLETE | high |
| 3 Entry and risk | IN PROGRESS (R08) | medium |
| 4 Backtest | Planned | — |
| 5 Dashboard | Planned | — |
| 6 MT5 live | Planned | — |

No date promises are made. A phase date is added only when its scope is
implemented and tested.
