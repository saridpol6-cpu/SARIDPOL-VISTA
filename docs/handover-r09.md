# SARIDPOL VISTA — Developer Handover (R09)

**Revision:** R09  
**Date:** 2026-12-13T17:54:35+07:00 (`Asia/Bangkok`)  
**Baseline HEAD (`origin/main` before R09):** `969255fc1e5dfc900b315787011cc85159dbd3c8`  
**Runtime Baseline:** `d495613ac2eb1ad6e8868565e5f65a8cdb10fe48` (R08 — unmodified)

---

## 1. Summary of Completed Work
- Pulled `origin/main` cleanly (`969255f`, no remote work overwritten).
- Re-verified R08 `.mq5` / `.ex5` SHA-256 hashes and compiled `SARIDPOL_VISTA_R08.mq5` with `MetaEditor64` `5.0.0.6380` (`0 errors, 1 warnings`, `1124 ms`).
- Executed **3 real headless MT5 Strategy Tester runs** on `Exness-MT5Trial6` `BTCUSDm`, `M5`, `100%` History Quality:
  - **30D Default (`InpMaxSpreadPoints=100`):** `8,638` bars, `WARN=8,638` (spread `640–1,920` pts > `100`), `ERROR=0`, `0` trades.
  - **30D (`InpMaxSpreadPoints=2500`):** `8,638` bars, `INFO=8,640`, `WARN=0`, `ERROR=0`, `BULL=2,534 / BEAR=3,438 / WAIT=2,666`, `0` trades.
  - **90D (`InpMaxSpreadPoints=2500`):** `25,914` bars, `INFO=25,916`, `WARN=0`, `ERROR=0`, `BULL=8,594 / BEAR=9,151 / WAIT=8,169`, `0` trades.
- Archived sanitized Tester log excerpt and 3 MT5-generated PNG charts in `mt5/evidence/r09/`.
- Full report & bridge proposal: `docs/r09-strategy-tester-report.md`.

## 2. Safety & Unchanged Artifacts
- `mt5/Experts/SARIDPOL_VISTA_R08.{mq5,ex5}`, Python source/runtime code, risk logic, and safety defaults (`VISTA_MODE_SIGNAL_ONLY`, `InpEnableExecution=false`, `allow_live: false`) were **not** modified.
- Zero live or demo orders sent (`Total Trades: 0`, `Total Deals: 0`).

## 3. Remaining Blockers & Next Bounded Increment
- **Findings:** `R09-F01` (default `InpMaxSpreadPoints=100` blocks 100% of Exness `BTCUSDm` bars where spread is `640–1,920` pts), `R09-F02` (version string warning 68), `R09-F03` (verbose bar logging).
- **Not Run / Not Implemented:** Live terminal chart attach (`Experts` tab), Demo Forward Test (`>= 20` days), Python Engines 01–08 ↔ MQL5 bridge, PHASE 4 backtest, `DEC-05` (branch protection), `DEC-06` (`R-12`/`R-20`).
- **Next Bounded Increment (R10):** Implement offline bar-export + Python `pipeline.py` replay signal bridge (plus fix `R09-F01`–`F03`) to test real VISTA Engines 01–08 decisions in MT5 Strategy Tester before enabling any demo-only order test.
