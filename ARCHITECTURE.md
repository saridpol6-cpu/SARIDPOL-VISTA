# ARCHITECTURE

Short summary. The full specification is `docs/SARIDPOL_VISTA_SPEC_V1.md`.

## 1. Layers

```
+-------------------------------------------------------------+
| Presentation   Dashboard, chart layers, explanation text    |
+-------------------------------------------------------------+
| API            CLI and optional local HTTP API              |
+-------------------------------------------------------------+
| Persistence    SQLite: setups, decisions, orders, audits    |
+-------------------------------------------------------------+
| Execution      Broker adapters, paper executor, idempotency |
+-------------------------------------------------------------+
| Risk           Portfolio Risk Supervisor (risk gate)        |
+-------------------------------------------------------------+
| Strategy       Entry, Objective, Trade Management           |
+-------------------------------------------------------------+
| Data           Feed adapter, bar store, symbol specs        |
+-------------------------------------------------------------+
| Core Domain    Regime, Value, Structure, Location, Candle   |
+-------------------------------------------------------------+
```

Dependency rule: arrows point down only. Core Domain imports nothing from Data,
Execution or Presentation. MT5 never appears in Core Domain.

## 2. Engine map

| Engine | Name | Main output |
|---|---|---|
| 01 | Market Regime | regime, trend direction/strength, volatility state |
| 02 | Market Value | VAS score, value zones, distance from value |
| 03 | Structural Intelligence | confirmed swings, structure state, liquidity events |
| 04 | Location Intelligence | retracement zones with invalidation |
| 05 | Candle & Momentum | Heikin-Ashi features, momentum state |
| 06 | Entry Intelligence | entry candidate (Mode A or Mode B) |
| 07 | Objective & Trade Management | targets, R:R, exit plan, position events |
| 08 | Portfolio Risk Supervisor | approve or reject, exposure limits, kill switch |

## 3. Data contract

Every engine receives an immutable `MarketContext` for one symbol and one
`decision_time`. It contains per-timeframe snapshots that use **closed bars
only**. Engines return frozen result objects plus a reason list.

```
MarketContext
├── symbol, decision_time, mode
├── timeframes: {D1, H4, H1, M15, M5, M1}
│   └── closed_bars, forming_bar (never used for confirmation)
└── symbol_spec
```

## 4. Determinism

- Same input data, same configuration and same code give the same output.
- No wall clock inside calculations. Time comes from `decision_time`.
- No global mutable state. No random values outside Monte Carlo with a seed.

## 5. Modes

`backtest`, `paper`, `live` share one core and differ only in the data source
and the executor. A mode switch changes wiring, never engine logic.

## 6. Status

| Layer / Scope | Current Status | Notes |
|---|---|---|
| Core Domain (`core/` — Engines 01–07, Indicator Core, models) | **Implemented (PHASE 2–3, R08)** | Pure deterministic Python; imports no Data/Config/Execution/MT5 (`test_architecture.py` passes) |
| Data, Store, Config, CLI (`data/`, `store/`, `config/`, `__main__.py`) | **Implemented (PHASE 2–3, R08)** | Closed-bar `BarStore`, YAML `SymbolSpec` with cost/precision metadata, strict config loader, live mode blocked |
| Strategy, Risk, Persistence (`pipeline.py`, `E08`, SQLite) | **Implemented (R08 vertical slice)** | `E08` 12 risk gates, WAL/FULL SQLite `OrderIntent` & reservations, restart reconciliation |
| Execution (`ExecutionPort`, `FakeBroker`) | **Implemented (test-only, R08)** | Deterministic test double only; no real/demo broker adapter in Python |
| MT5 EA Prototype (`mt5/Experts/SARIDPOL_VISTA_R08.{mq5,ex5}`) | **Compiled prototype (Strategy Tester NOT RUN)** | MetaEditor64 `5.0.0.6380` (`0 errors, 1 warning`); non-executing; Python↔MT5 bridge NOT implemented |
| Backtest, API/Presentation, Live MT5 Adapter | **Planned (PHASE 4–6) — NOT IMPLEMENTED** | No backtest engine, dashboard, continuous paper runner, or live trading exists |
