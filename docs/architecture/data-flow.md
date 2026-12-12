# Data Flow Diagram

Version 1.0 — 2026-12-12T12:00:19+07:00 — PHASE 1 design, not implemented.

## 1. Level 0 — context

```mermaid
graph LR
    P[Data Provider<br/>historical or live] -->|OHLCV| S[(Bar Store)]
    B[Broker MT5<br/>PHASE 6] -->|ticks, spreads, account| S
    S --> CORE[Trading Intelligence Core]
    CFG[Config<br/>YAML + .env] --> CORE
    CORE --> DEC[(Decision Store<br/>setups and reasons)]
    DEC --> UI[Dashboard]
    CORE -->|order intent| RISK[Risk Supervisor]
    RISK -->|approved order| EXEC[Execution]
    EXEC --> B
```

## 2. Level 1 — per-bar flow

```mermaid
sequenceDiagram
    participant Feed
    participant Store
    participant Ind as Indicator Core
    participant E01 as Engine 01 Regime
    participant E02 as Engine 02 Value
    participant E03 as Engine 03 Structure
    participant E04 as Engine 04 Location
    participant E05 as Engine 05 Candle
    participant Orch as Setup Orchestrator
    participant E06 as Engine 06 Entry
    participant E07 as Engine 07 Objective
    participant E08 as Engine 08 Risk
    participant Exec as Execution
    participant DB as SQLite

    Feed->>Store: closed bar (symbol, tf, close_time)
    Store->>Ind: append closed bar
    Ind->>E05: HA + ATR + EMA features
    E05->>E01: momentum features
    Ind->>E02: VWAP / AVWAP series
    Ind->>E03: swings from closed bars
    E03->>E01: structure context
    E01-->>Orch: regime result
    E02-->>Orch: VAS and value zones
    E03-->>Orch: structure state
    E04-->>Orch: location zones
    Orch->>DB: setup state and reasons
    Orch->>E06: evaluate triggers
    E06->>E07: entry candidate
    E07->>E08: order intent with R:R and costs
    E08-->>Orch: APPROVE or REJECT
    E08->>Exec: approved order
    Exec->>DB: order + idempotency key
    Exec-->>E08: broker response or timeout
    E08->>DB: position state
```

## 3. Backtest path

```
History file(s) -> Candle Validator -> Bar Store (replay clock)
-> Core Domain -> Setup Orchestrator -> Entry -> Risk
-> Simulated Executor (spread, slippage, delay, partial fill)
-> Trade Ledger -> Metrics Report -> research/reports/*.md
```

Key rules:

- The replay clock is the only time source. No `datetime.now()` in the pipeline.
- The simulator fills at `next_bar_open` plus slippage, or inside the bar only
  when the configured model allows it.
- Metrics keep a split by entry mode and by regime.

## 4. Live path (PHASE 6)

```
MT5 adapter -> tick/bar events -> Bar Store -> Core Domain
-> Setup Orchestrator -> Entry -> Risk Gate -> Idempotency -> Order Adapter
-> Position Adapter -> Reconciliation loop -> SQLite audit
```

Extra rules:

- On startup, reconcile open orders and positions with the broker before any
  new order.
- A connection loss moves the system to `DEGRADED`: no new entries, existing
  positions handled by the broker-side stops.
- Duplicate detection uses `client_order_id` and the broker ticket together.

## 5. Data ownership

| Data | Owner | Storage |
|---|---|---|
| Raw bars | Bar Store | RAM plus SQLite cache |
| Derived indicators | Indicator Core | RAM, incremental |
| Engine results | Engine, frozen | passed by value |
| Setups and reasons | Orchestrator | SQLite |
| Orders and fills | Execution | SQLite |
| Audit log | Persistence | SQLite, append only |
| Configuration | Config loader | YAML plus `.env` |

## 6. Time rules

1. Every bar carries `open_time`, `close_time` and `available_time`.
2. Only bars with `close_time <= decision_time` enter a calculation.
3. Bar timestamps are stored in UTC, displayed in `Asia/Bangkok`.
4. `available_time` may be later than `close_time` when a feed delays delivery.
   The engine uses `available_time` to prevent look-ahead.
