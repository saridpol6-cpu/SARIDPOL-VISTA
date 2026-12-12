# SARIDPOL VISTA — Delivery Acceleration Plan (R07.1)

**Revision:** R07.1  
**Date:** 2026-12-12T19:34:45+07:00 (`Asia/Bangkok`)  
**Baseline Commit (`origin/main` before R07.1):** `34807820d9467c2d4d93f4916ea8b0b4755a60d0`  
**Status:** Documentation Alignment Only (No runtime code or `.mq5`/`.ex5` exists yet)

---

## 1. Final Product Objective (Non-Negotiable Outcome)

The final deliverable of **SARIDPOL VISTA** is **not** merely a Python research library, CLI, dashboard, or signal generator. It is a tested, deployable **MetaTrader 5 Expert Advisor (EA)** capable of placing, modifying, and closing trades under risk safeguards and explicit owner authorization:

1. Working MT5 Expert Advisor source file (`.mq5`).
2. Successfully compiled EA binary (`.ex5`) produced by **MetaEditor** (never renamed/fabricated from source).
3. MT5 execution integration receiving validated decisions from broker-independent VISTA intelligence/risk components, executing and managing orders only after explicit Engine 08 approval and `order_intent` persistence.
4. Runtime broker-symbol discovery and alias/suffix mapping (e.g., `BTCUSD` ↔ `BTCUSDm`), never hardcoded.
5. Deterministic strategy/risk logic, explainable Thai/English reasons, persistent SQLite audit trail, and restart/reconnection recovery.
6. Progressive test evidence: unit/integration → **MT5 Strategy Tester** → **Demo forward test** → **explicitly authorized Live test**.
7. Clear installation, configuration, operation, recovery, and troubleshooting guide for Windows/MT5.

> **Safety Statement:** *“Live trading not implemented”* describes the **current development stage (`0.3.1`)**, not the final product definition. Demo and live remain separated configurations/permissions; live execution stays **disabled by default** (`allow_live: false`) until explicit owner authorization after Milestone D passes.

---

## 2. Clean Architecture Boundary

- **Broker-Independent Core Domain (Python):** Engines 01–08, `SetupOrchestrator`, deterministic risk/sizing logic. **Never imports MetaTrader5.**
- **Execution Boundary (MT5 Adapter / EA Integration):** Separate layer bridging approved `OrderIntent` ↔ `.mq5`/`.ex5` EA execution, broker symbol info, spread/session checks, order placement/modification/close, and restart reconciliation.

---

## 3. Evidence-Based Milestone Progress Dashboard

| Milestone | Deliverable | Status | Evidence / Commit / Artifact | Acceptance Criteria | Blocking Owner Decision |
|---|---|---|---|---|---|
| **A — Decision Closure & Implementation Start** | Close only the true blockers (`DEC-01`–`DEC-04`) for the first coding slice; keep `DEC-05`/`DEC-06` non-blocking for synthetic work | **BLOCKED** | R07 brief (`3480782`): `docs/phase-3-owner-decision-brief-r07.md` | Explicit written owner choices recorded for `DEC-01`–`DEC-04` | `DEC-01`, `DEC-02`, `DEC-03`, `DEC-04` |
| **B — First Executable Vertical Slice** | Thin end-to-end Python pipeline: closed bars → E01–E05 → minimal E06 setup/trigger → E07 plan/stop → E08 12-gate risk check → `order_intent` → fake/test `ExecutionPort` (SQLite persistence optional/stubbed or minimal) | **NOT STARTED** | None yet | Deterministic synthetic integration test passes end-to-end; runnable CLI/demo script produces explained decision + risk approval/rejection; `pytest` + CI pass | `DEC-01`–`DEC-04` |
| **C — MT5-Connected Test EA (Prototype)** | Minimal `.mq5` EA + MT5 adapter connecting to terminal; symbol alias mapping (`BTCUSDm`), precision/volume/spread/session checks; Strategy Tester & Demo mode only; real MetaEditor build to `.ex5` | **NOT STARTED** | **No `.mq5` or `.ex5` exists yet** | Compiles with MetaEditor (`0` errors); compiler version, build log, and `.ex5` SHA-256 recorded; safe read of account/symbol/bars verified | None beyond Milestone B + local Windows/MT5 terminal access |
| **D — Strategy Tester & Demo Forward Test** | Repeatable **MT5 Strategy Tester** runs (recorded symbol, TF, dates, modelling mode, spread/commission, inputs, HTML/XML report) + Demo forward test with logs & restart/reconnect verification | **NOT STARTED** | None yet | Reproducible Strategy Tester report + Demo forward log (>= 20 trading days before live gate per `roadmap.md`); drawdown, expectancy, PF, trade count, slippage, errors, and risk limits documented | `DEC-06` (`R-12`/`R-20` broker/data terms before live/real data) |
| **E — Controlled Live-Readiness Gate** | Opt-in live configuration, verified broker terms/account type, hard risk limits, emergency stop, operational checklist | **NOT STARTED** | None yet | Written owner authorization + all Milestone D checks green; live stays off by default on install/update/restart | Explicit owner live authorization + `DEC-06` |

> **Earliest MT5 Strategy Tester Target:** **Milestone C → D.** No dashboard, FastAPI UI, AI/ML model, or optional indicator may delay reaching Milestone C.

---

## 4. Parallel Work vs. Hard Dependencies

- **Hard Sequential Path:** `Milestone A (DEC-01..04)` → `Milestone B (Python Vertical Slice)` → `Milestone C (.mq5/.ex5 Compile & Connect)` → `Milestone D (Strategy Tester & Demo)` → `Milestone E (Controlled Live Gate)`.
- **Can Run in Parallel (Non-Blocking):**
  - `DEC-05` (GitHub branch protection on `main`)
  - `DEC-06` (Data provider / broker Terms of Service verification `R-12`/`R-20`) — blocks real external historical data (PHASE 4) and live broker use (Milestone E), **not** synthetic Milestone B tests.
  - Optional Dashboard/API (PHASE 5) and Benchmark Harness (`W1`–`W6`) — **deferred** until after Milestone C/D produces real Strategy Tester results.

---

## 5. Delivery Anti-Bloat Rules

1. **Thin vertical slice first:** Deliver one working end-to-end path before expanding all triggers or optional features.
2. **No dashboard/AI/ML prerequisites:** Strategy Tester prototype (`Milestone C`) comes **before** dashboard, charts, or advanced analytics.
3. **No new frameworks/dependencies** without a concrete acceptance requirement recorded in `CHANGELOG.md`.
4. **Narrow initial strategy scope:** Start with `BTCUSD` and broker aliases (e.g., `BTCUSDm`); no Martingale or Grid recovery sizing.
5. **No fake filters:** Every filter must have a documented purpose, unit test, and measurable effect.
6. **Code over endless design:** Every subsequent increment **must end with an executable, testable artifact**—no new open-ended research/design cycle without a concrete blocker.
