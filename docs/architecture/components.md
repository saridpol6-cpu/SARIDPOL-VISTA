# System Component Diagram

Version 1.0 — 2026-12-12T12:00:19+07:00 — PHASE 1 design, not implemented.

## 1. Component diagram

```mermaid
graph TB
    subgraph Presentation
        UI[Dashboard<br/>regime / zones / risk]
        CH[Chart Layers<br/>candles, HA, VWAP, zones]
        EX[Explanation Text]
    end

    subgraph API
        CLI[CLI]
        HTTP[Local HTTP API - optional]
    end

    subgraph Strategy
        E06[Engine 06<br/>Entry Intelligence]
        E07[Engine 07<br/>Objective and Trade Management]
        SM[Setup Orchestrator<br/>setup state machine]
    end

    subgraph Risk
        E08[Engine 08<br/>Portfolio Risk Supervisor<br/>RISK GATE]
    end

    subgraph CoreDomain
        E01[Engine 01<br/>Market Regime]
        E02[Engine 02<br/>Market Value]
        E03[Engine 03<br/>Structural Intelligence]
        E04[Engine 04<br/>Location Intelligence]
        E05[Engine 05<br/>Candle and Momentum]
        IND[Indicator Core<br/>ATR, EMA, VWAP, AVWAP, HA]
    end

    subgraph Data
        FEED[Feed Adapter<br/>csv / sqlite / mt5]
        STORE[Bar Store<br/>closed bars only]
        SPEC[Symbol Spec Registry]
    end

    subgraph Execution
        EXEC[Execution Port]
        PAPER[Paper Executor]
        BROKER[MT5 Broker Adapter]
        IDEM[Idempotency Layer]
    end

    subgraph Persistence
        DB[(SQLite<br/>setups, decisions, orders, audit)]
    end

    FEED --> STORE
    STORE --> IND
    SPEC --> E07
    IND --> E01
    IND --> E02
    IND --> E05
    E05 --> E01
    E02 --> E01
    E03 --> E01
    E01 --> SM
    E02 --> SM
    E03 --> SM
    E04 --> SM
    E05 --> SM
    SM --> E06
    E06 --> E07
    E07 --> E08
    E08 --> EXEC
    EXEC --> PAPER
    EXEC --> IDEM
    IDEM --> BROKER
    SM --> DB
    E08 --> DB
    EXEC --> DB
    DB --> UI
    SM --> EX
    EX --> UI
    E03 --> CH
    E04 --> CH
    E02 --> CH
    UI --> CLI
    UI --> HTTP
```

## 2. Responsibility table

| Component | Owns | Must not do |
|---|---|---|
| Indicator Core | pure math: ATR, EMA, VWAP, AVWAP, HA | read files, call broker |
| Engine 01 Regime | market state classification | create entries |
| Engine 02 Value | VAS, value zones | decide direction |
| Engine 03 Structure | swings, breaks, sweeps | set targets |
| Engine 04 Location | zones and invalidation | approve risk |
| Engine 05 Candle | HA features, momentum | act as a signal |
| Setup Orchestrator | lifecycle, link `setup_id` | compute indicators |
| Engine 06 Entry | trigger logic, Mode A/B | size positions |
| Engine 07 Objective/Trade Mgmt | targets, R:R, exits | bypass risk gate |
| Engine 08 Risk Supervisor | limits, kill switch | generate signals |
| Execution Port | send order, map response | compute risk |
| Idempotency Layer | dedupe order keys | retry blindly |
| Persistence | audit trail, recovery | hold secrets |
| Presentation | explain decisions | hide a WAIT reason |

## 3. Dependency rules

- Core Domain depends on nothing but the standard library and NumPy/Pandas.
- Risk depends on Core Domain only for read-only values.
- Execution depends on Risk output. Execution never calls an engine.
- Presentation reads stored results and live events. It does not compute.
- No cycle is allowed between layers. `tests/unit/test_architecture.py`
  (PHASE 2) will check imports mechanically.
