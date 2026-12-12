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
| Core Domain (`core/` — Engines 01–05, Indicator Core, models) | **Implemented (PHASE 2, `0.3.1`)** | Pure deterministic Python, 95% coverage; imports no Data/Config/Execution/MT5 |
| Data, Store, Config, CLI (`data/`, `store/`, `config/`, `__main__.py`) | **Implemented (PHASE 2, `0.3.1`)** | Closed-bar `BarStore`, YAML `SymbolSpec`, strict config loader, live mode blocked |
| Strategy, Risk, Persistence (`E06`–`E08`, `SetupOrchestrator`, SQLite) | **Designed (R06) — NOT IMPLEMENTED** | Specifications in `docs/phase-3-preimplementation-design-r06.md`; PHASE 3 not started |
| Execution, Backtest, API/Presentation, MT5 Adapter | **Planned (PHASE 4–6) — NOT IMPLEMENTED** | No backtest, dashboard, paper trading, broker adapter, or live trading exists |
