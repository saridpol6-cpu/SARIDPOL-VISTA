# SARIDPOL VISTA — R09 MT5 Strategy Tester Validation Report

**Revision:** R09  
**Date:** 2026-12-13T17:54:35+07:00 (`Asia/Bangkok`)  
**Baseline HEAD (`origin/main` before R09):** `969255fc1e5dfc900b315787011cc85159dbd3c8` (R08.2)  
**Runtime Baseline:** `d495613ac2eb1ad6e8868565e5f65a8cdb10fe48` (R08)  
**Scope:** Headless MT5 Strategy Tester validation of unmodified `SARIDPOL_VISTA_R08.mq5` (compiled cleanly with MetaEditor64) on `BTCUSDm`, `M5` (30-day & 90-day). **No live/demo orders sent. No strategy profitability claimed.**

---

## 1. Environment & Artifact Verification

- **Host:** Windows PC with MetaTrader 5 & MetaEditor64 `5.0.0.6380` (Tester Agent build `6410`, `X64 Regular`).
- **History Source:** Local cached `Exness-MT5Trial6` `BTCUSDm` (`2024.hcc`, `2025.hcc`, `2026.hcc`; History Quality **`100%`**).
- **Repository `.mq5` SHA-256:** `93345FFD7D95858E6D0B74FBFA76DD3C44E19EFA34CFBAA235C6BFBC48E5C49D` (unchanged).
- **Repository `.ex5` SHA-256:** `3516054D9E2CA25B3802D7FA5D09A06D085DC4FC383754D1A873A3871023A704` (`26,668` bytes, unchanged).
- **MetaEditor64 Re-Compile Check (in MT5 data folder):** **`0 errors, 1 warnings`** (`warning 68: version '0.800' is incompatible with MQL5 Market, must be xxx.yyy`, `1124 ms elapsed`, `cpu='X64 Regular'`).
- **Safety Defaults Maintained:** `InpExecutionMode = VISTA_MODE_SIGNAL_ONLY (0)`, `InpEnableExecution = false`, `allow_live: false`.

---

## 2. Real Strategy Tester Execution Results (`BTCUSDm`, `M5`, Model: 1-minute OHLC)

| Run | Period | `InpMaxSpreadPoints` | Elapsed | Bars | Ticks | Quality | `[INFO]` | `[WARN]` | `[ERROR]` | Signals (`BULL / BEAR / WAIT`) | Blocked Spread | Blocked Stale | Trades / Deals | Net Profit |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| 30D Default | `2026.11.11`–`2026.12.11` | `100` (default) | `22.22s` | `8,638` | `172,732` | `100%` | `2` | `8,638` | `0` | `0 / 0 / 0` | `8,638` | `0` | `0 / 0` | `0.00` |
| 30D Spread2500 | `2026.11.11`–`2026.12.11` | `2500` (test `.set`) | `7.11s` | `8,638` | `172,732` | `100%` | `8,640` | `0` | `0` | `2,534 / 3,438 / 2,666` | `0` | `0` | `0 / 0` | `0.00` |
| 90D Spread2500 | `2026.09.12`–`2026.12.11` | `2500` (test `.set`) | `7.12s` | `25,914` | `518,204` | `100%` | `25,916` | `0` | `0` | `8,594 / 9,151 / 8,169` | `0` | `0` | `0 / 0` | `0.00` |

> **Important boundary:** `Total Net Profit: 0.00` and `Total Trades: 0` reflect a **non-executing prototype** (`OrderSend`/`CTrade` not called). This is **not** a backtest or profitability result for the VISTA strategy.

---

## 3. Validation Matrix (`PASS / FAIL / BLOCKED / NOT RUN`)

| Check | Status | Evidence |
|---|---|---|
| GitHub preflight & `.mq5`/`.ex5` SHA-256 | **PASS** | `origin/main` up to date at `969255f`; SHA-256 matches R08/R08.2 |
| MetaEditor64 compile (`5.0.0.6380`) | **PASS** | `0 errors, 1 warnings` (`warning 68`), `1124 ms` |
| Symbol Mapping (`BTCUSD` -> `BTCUSDm`) | **PASS** | `Initialized symbol=BTCUSDm digits=2 point=0.01000000 tick_size=0.01000000 tick_value=0.0100 vol=[0.0100,200.0000,step=0.0100]` |
| Closed-Bar Processing (`M5`, `shift=1`) | **PASS** | Exact 5-minute spacing; `8,638` bars (30D) and `25,914` bars (90D) evaluated with zero gaps or duplicate bar logs |
| EMA 20/50 Prototype Calculation | **PASS** | Ran cleanly on all `8,638` (30D) and `25,914` (90D) closed bars under `InpMaxSpreadPoints=2500` |
| Spread Gate Behavior | **PASS (with Finding)** | Fail-closed gate worked as coded; **Finding R09-F01:** default `InpMaxSpreadPoints=100` (`$1.00`) blocks **100%** of Exness `BTCUSDm` bars (observed spread: min `640`, max `1,920`, avg `651.63` pts) |
| Quote Freshness Check | **PASS** | `BLOCKED_STALE=0` across all 3 runs |
| Init / Deinit / Runtime Logs | **PASS** | Clean `Initialized` and `Deinitialized (reason=1)`; `ERROR=0`, `ORDER_ERR=0` |
| Non-Executing Safety | **PASS** | `VISTA_MODE_SIGNAL_ONLY`, `InpEnableExecution=false`; `0` trades, `0` deals |
| Tester Chart Artifacts (PNG) | **PASS** | Saved to `mt5/evidence/r09/` (`r09_30d_default.png`, `r09_30d_spread2500.png`, `r09_90d_spread2500.png`) + `r09_tester_log_excerpt.txt` |
| Live Terminal Chart Attach & `Experts` Tab Log | **NOT RUN** | Headless Strategy Tester executed; interactive live/demo chart attachment was not run |
| Demo Forward Test (>= 20 trading days) | **NOT RUN** | Deferred to Milestone D after Python↔MT5 bridge is ready |
| Python Engines 01–08 ↔ MQL5 Bridge | **NOT IMPLEMENTED** | R08 prototype contains only EMA 20/50 context & pre-trade checks |
| VISTA Strategy Profitability / Backtest | **NOT RUN** | Requires PHASE 4 backtest engine or bridged E01–E08 execution |

---

## 4. Issues & Findings

1. **R09-F01 (Medium — Default Spread Threshold Mismatch):** `InpMaxSpreadPoints = 100` in `SARIDPOL_VISTA_R08.mq5` assumes `$1.00` max spread on a `digits = 2` symbol, whereas `Exness-MT5Trial6` `BTCUSDm` spreads ranged `640–1,920` pts (`$6.40–$19.20`, avg `$6.52`). Recommend calibrating the default (or loading symbol-specific spread limits from `configs/symbols/BTCUSD.yaml`) in the next code increment — **not** modified in R09 to keep the R08 artifact untouched.
2. **R09-F02 (Low — MQL5 Market Version Warning):** `warning 68: version '0.800' is incompatible with MQL5 Market, must be xxx.yyy` (cosmetic; can change to `"0.80"` or `"1.00"` in next `.mq5` revision).
3. **R09-F03 (Expected Boundary — Log Volume):** Logging every M5 closed bar creates ~25,916 lines over 90 days (`8.8 MB` combined daily log). Add a configurable `InpVerboseBarLog` flag when building the bridged EA.

---

## 5. Proposal: Connecting Python Engines 01–08 for Real Strategy Testing

To test the actual VISTA decision pipeline (Engines 01–08 + SQLite `OrderIntent` + 12 risk gates) inside MT5 without bypassing risk controls:

1. **Architecture (Recommended: Local Loopback JSON Service or File-Queue IPC):**
   - **Option A (Strategy Tester compatible — File/CSV Replay or Offline Signal Export):** Export closed M5/M15/H1/H4/D1 bars from MT5 -> run Python `pipeline.py` (Engines 01–08 + SQLite + `RiskSupervisor`) -> export deterministic `OrderIntent` schedule -> replay inside MT5 Strategy Tester EA. **Zero network/WebRequest restrictions inside Tester.**
   - **Option B (Demo Forward Test — Local `127.0.0.1` HTTP Bridge):** Python local service exposes `/evaluate` returning frozen `TradePlan` + `RiskDecision` + `client_order_id`; MQL5 EA calls `WebRequest` (whitelisted `127.0.0.1` only), verifies schema/freshness/idempotency, and persists state.
2. **Mandatory Safeguards:** Keep `allow_live: false` and demo-account-only checks (`ACCOUNT_TRADE_MODE_DEMO`), never Martingale/Grid, enforce `InpMaxSpreadPoints` from `BTCUSD.yaml`, and add regression tests for bridge contract & timeout fail-closed behavior before enabling any demo order execution.
