# SARIDPOL VISTA — MT5 Expert Advisor Prototype (R08)

This folder holds the first real **MetaTrader 5 Expert Advisor** prototype for
SARIDPOL VISTA:

- Source: `mt5/Experts/SARIDPOL_VISTA_R08.mq5`
- Compiled binary (real MetaEditor build): `mt5/Experts/SARIDPOL_VISTA_R08.ex5`

## Verified MetaEditor Build (R08 — 2026-12-12)

- **Compiler:** `MetaEditor64` `5.0.0.6380` (`X64 Regular`)
- **Result:** **`0 errors, 1 warnings`** (`833 ms elapsed`; warning 68 is the
  optional MQL5 Market `xxx.yyy` version-string formatting check)
- **Output binary:** `SARIDPOL_VISTA_R08.ex5` (`26668` bytes)
- **SHA-256 (`.mq5`):** `93345FFD7D95858E6D0B74FBFA76DD3C44E19EFA34CFBAA235C6BFBC48E5C49D`
- **SHA-256 (`.ex5`):** `3516054D9E2CA25B3802D7FA5D09A06D085DC4FC383754D1A873A3871023A704`

## Reproducible Windows Compilation Command

```powershell
$src = "<repo>\mt5\Experts\SARIDPOL_VISTA_R08.mq5"
$log = "<repo>\mt5\Experts\SARIDPOL_VISTA_R08.compile.log"
$me  = "C:\Program Files\MetaTrader 5\metaeditor64.exe"
Start-Process -FilePath $me -ArgumentList "/compile:`"$src`" /log:`"$log`"" -Wait
Get-Content -Path $log -Encoding Unicode
```

## Prototype Scope & Safety Boundaries

- **Safe defaults:** `InpExecutionMode = VISTA_MODE_SIGNAL_ONLY`, `InpEnableExecution = false`.
- **No order execution in R08:** `OrderSend` / `CTrade` are intentionally never called.
- **No Martingale, no Grid, no DLL imports, no WebRequest, no embedded secrets.**
- **Symbol alias resolution:** resolves canonical `BTCUSD` to broker aliases (such as `BTCUSDm`, `BTCUSD.m`, `BTCUSD.r`, or prefix match).
- **MT5 Strategy Tester / Attach / Forward Test:** **NOT RUN** in R08. This README records compilation only.
- **Not yet connected:** Python Engines 01–08, SQLite persistence, and portfolio risk reservations are not yet bridged to this `.mq5` prototype.
