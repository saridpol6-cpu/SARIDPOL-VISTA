# Engine Interface Definitions

Version 1.0 — 2026-12-12T12:00:19+07:00 — PHASE 1 contract. Not implemented.

These are contracts. PHASE 2 must implement them without changing the shape of
the public fields. A change needs a `CHANGELOG.md` entry and a version bump.

---

## 0. Shared data models

```python
# All models are frozen (immutable). Times are UTC. Money is Decimal or float
# with documented precision. Every result carries reasons.

@dataclass(frozen=True)
class Bar:
    symbol: str
    timeframe: str        # "M1" | "M5" | "M15" | "H1" | "H4" | "D1"
    open_time: datetime
    close_time: datetime
    available_time: datetime   # when the feed delivered it
    open: float
    high: float
    low: float
    close: float
    volume: float

@dataclass(frozen=True)
class SymbolSpec:
    symbol: str
    aliases: tuple[str, ...]
    contract_size: float
    tick_size: float
    tick_value: float
    volume_step: float
    volume_min: float
    volume_max: float
    sessions: tuple[Session, ...]
    currency: str

@dataclass(frozen=True)
class MarketContext:
    symbol: str
    decision_time: datetime
    mode: str                       # backtest | paper | live
    spec: SymbolSpec
    timeframes: Mapping[str, TimeframeView]
    # TimeframeView: closed_bars, forming_bar, bar_close_time

@dataclass(frozen=True)
class Reason:
    code: str          # stable machine code, e.g. "VALUE_NOT_ACCEPTED"
    text_th: str       # Thai explanation for the dashboard
    text_en: str
    severity: str      # info | warn | block

class EngineResult:    # base
    engine_id: str
    engine_version: str
    symbol: str
    decision_time: datetime
    input_snapshot_id: str     # hash of the inputs used
    reasons: tuple[Reason, ...]
    valid: bool                # False means "do not use this output"
```

Contract rules:

1. An engine receives `MarketContext` and its own config section. It reads
   nothing else.
2. An engine never mutates its inputs and never keeps state between calls
   except an explicit, documented cache that must be deterministic.
3. `valid=False` must come with at least one `Reason` of severity `block`.
4. All engines must be callable twice with the same context and give equal
   results.

---

## 1. Engine 01 — Market Regime

```python
def evaluate(ctx: MarketContext, cfg: RegimeConfig) -> RegimeResult
```

`RegimeResult` fields:

| Field | Type | Range |
|---|---|---|
| `regime` | enum | `trend_up`, `trend_down`, `range`, `transition`, `volatility_expansion`, `abnormal` |
| `trend_direction` | enum | `up`, `down`, `none` |
| `trend_strength` | float | 0-100 |
| `volatility_state` | enum | `low`, `normal`, `high`, `extreme` |
| `confidence` | float | 0-1 |
| `evidence` | tuple | one entry per evidence family with its own score |
| `invalidation_conditions` | tuple | machine-checkable conditions |

Requirements: at least `min_evidence_families` (default 3) must agree.
`abnormal` sets `valid=False` for downstream setup creation.

---

## 2. Engine 02 — Market Value

```python
def evaluate(ctx: MarketContext, cfg: ValueConfig) -> ValueResult
```

| Field | Type | Notes |
|---|---|---|
| `vas` | float | Value Acceptance Score, -1..+1 |
| `reference_vwap` | float | chosen VWAP value at `decision_time` |
| `vwap_slope_atr` | float | slope in ATR units per bar |
| `distance_atr` | float | (price - vwap) / ATR |
| `bars_above` / `bars_below` | int | closed bars in the window |
| `state` | enum | `accepted_above`, `accepted_below`, `rejected_above`, `rejected_below`, `balanced` |
| `value_zones` | tuple | upper/lower price pairs |
| `migration` | enum | `rising`, `falling`, `flat` |

---

## 3. Engine 03 — Structural Intelligence

```python
def evaluate(ctx: MarketContext, cfg: StructureConfig) -> StructureResult

@dataclass(frozen=True)
class SwingPoint:
    swing_id: str
    kind: str            # high | low
    price: float
    bar_index: int
    event_time: datetime
    confirmation_time: datetime   # bar that confirmed it
    strength: int

@dataclass(frozen=True)
class StructureEvent:
    event_id: str
    kind: str            # BOS | CHOCH | SWEEP | FAILED_BREAK | WICK_BREAK
    level: float
    close_confirmed: bool
    event_time: datetime
    confirmation_time: datetime
    invalidated_at: datetime | None
```

`StructureResult` also carries `state` (see `docs/state-machines.md`),
`active_structures`, `parent_structure_id`, `invalidation_rule`.

---

## 4. Engine 04 — Location Intelligence

```python
def evaluate(ctx: MarketContext, structure: StructureResult,
             cfg: LocationConfig) -> LocationResult

@dataclass(frozen=True)
class Zone:
    zone_id: str
    zone_type: str          # retracement | extension | pullback | invalidation
    ratio: float | None
    upper_price: float
    lower_price: float
    source_structure_id: str
    creation_timestamp: datetime
    invalidation_condition: str
    active: bool
```

Anchors come only from confirmed structures. A zone with an unconfirmed source
must not be returned as active.

---

## 5. Engine 05 — Candle & Momentum

```python
def evaluate(ctx: MarketContext, cfg: CandleConfig) -> CandleResult
```

| Field | Type | Notes |
|---|---|---|
| `ha_bars` | tuple | HA OHLC computed from closed bars only |
| `direction` | int | +1 bull, -1 bear, 0 flat |
| `body_ratio` | float | body / range |
| `upper_wick_ratio` | float | 0-1 |
| `lower_wick_ratio` | float | 0-1 |
| `consecutive_count` | int | same-direction closed HA bars |
| `body_change` | float | body expansion (+) or contraction (-) |
| `momentum` | float | normalized HA momentum, -1..+1 |
| `persistence` | float | 0-1 direction persistence in the window |

---

## 6. Engine 06 — Entry Intelligence

```python
def evaluate(ctx: MarketContext, *, mode: str, regime: RegimeResult,
             value: ValueResult, structure: StructureResult,
             location: LocationResult, candle: CandleResult,
             cfg: EntryConfig) -> EntryResult

@dataclass(frozen=True)
class EntryCandidate:
    candidate_id: str
    mode: str                  # "A_proactive" | "B_confirmed"
    side: str                  # buy | sell
    trigger_type: str
    trigger_time: datetime
    entry_price: float
    invalidation_price: float
    location_zone_id: str
    evidence: tuple[Reason, ...]
```

`mode` is fixed at creation. Triggers are pure functions
`f(window) -> bool | TriggerHit` and each has a unit test.

---

## 7. Engine 07 — Objective & Trade Management

```python
def plan(ctx: MarketContext, candidate: EntryCandidate,
         cfg: ObjectiveConfig) -> TradePlan

def manage(ctx: MarketContext, position: PositionState,
           plan: TradePlan, cfg: ManagementConfig) -> ManagementDecision
```

`TradePlan` fields: `targets` (list of `{kind, price, r_multiple}`),
`risk_distance`, `expected_reward`, `rr_ratio`, `costs`
(`spread`, `slippage`, `commission`), `net_rr`, `remaining_target_distance`,
`time_exit_at`, `invalidation_rule`.

`ManagementDecision` actions: `hold`, `move_stop`, `take_partial`, `close`,
`structure_exit`, `time_exit`. Every decision carries a reason and is written
to the audit log.

---

## 8. Engine 08 — Portfolio Risk Supervisor

```python
def authorize(order_intent: OrderIntent, portfolio: PortfolioState,
              cfg: RiskConfig) -> RiskDecision

@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    failed_checks: tuple[str, ...]
    position_size: float | None      # 0 or None when rejected
    risk_amount: float | None
    limit_snapshot: Mapping[str, float]
    decided_at: datetime
```

Checks in order: duplicate key, market session, spread limit, risk per trade,
daily loss, daily drawdown, max drawdown, max open positions, aggregate
exposure, correlated exposure, portfolio risk, emergency stop.

The first failing check stops the sequence. The decision is final.

---

## 9. Setup Orchestrator

```python
class SetupOrchestrator:
    def on_bar(self, ctx: MarketContext) -> SetupEvent | None
    def on_timer(self, now: datetime) -> tuple[SetupEvent, ...]
    def recover(self, store: SetupStore) -> None
```

Outputs a `SetupEvent` with `setup_id`, `previous_state`, `new_state`,
`reasons` and `payload`.

---

## 10. Error contract

| Exception | When | Handling |
|---|---|---|
| `DataIntegrityError` | missing bar, duplicate time, bad OHLC | block the symbol, log |
| `ConfigError` | invalid config value | refuse to start |
| `BrokerTimeout` | no response in time | query state, do not resend |
| `BrokerRejection` | broker refused the order | mark `EXECUTION_FAILED` |
| `RiskBlocked` | risk gate refused | mark `REJECTED_BY_RISK` |

## 11. Versioning

Each engine exposes `ENGINE_VERSION`. A behaviour change to a released engine
requires a minor version bump and a CHANGELOG entry. Statistics from different
engine versions are never mixed in one report.

---

## 12. PHASE 2 additions (implemented)

Implemented in `src/saridpol_vista/core/` (version `0.3.0`). Every change is
additive: no field of the PHASE 1 contract changed shape.

- `MarketContext.timezone` (`tzinfo`, default UTC). Session VWAP needs the
  project timezone to place a bar inside a session.
- `SwingPoint.label` (`HH`, `HL`, `LH`, `LL` or empty) and one extra event kind,
  `INVALIDATION`, which marks the end of a structure.
- `StructureEvent.direction` (`up`, `down`, `none`).
- Each engine result carries the timeframe it used, so a report can show which
  timeframe produced the value.
- `EngineResult.input_snapshot_id` is a 16-character SHA-256 prefix of the exact
  closed bars and parameters used. Two different results with the same snapshot
  id are a defect.
- Engine signature: `evaluate(ctx, cfg)` or `evaluate(ctx, cfg, indicators)`,
  where `indicators` is the shared `indicators` configuration section
  (`atr_period`, `ema_fast`, `ema_slow`, `ema_trend`, `vwap_slope_lookback`,
  `vwap_session_reset`). Without it the documented defaults apply.
- Engine 04 also takes the structure result: `location.evaluate(ctx, structure,
  cfg, indicators)`.
- Only closed bars enter a calculation: `usable_bars()` drops any bar whose
  `close_time` or `available_time` is after `decision_time`.

Reason codes are stable. A code is never renamed without a CHANGELOG entry.

---

## 13. PHASE 2 audit additions (version 0.3.1)

Additive contract changes from the PHASE 2 audit. Every new field has a default,
so a PHASE 2 caller keeps working.

### 13.1 Input

```python
@dataclass(frozen=True)
class SpreadSnapshot:
    current: float | None                  # None = the feed published no spread
    history: tuple[float | None, ...] = () # earlier closed bars, baseline samples
    unit: str = "price"
    source: str = "unknown"                # documented data source name

@dataclass(frozen=True)
class MarketContext:
    ...
    spread: SpreadSnapshot | None = None   # audit F-05
```

### 13.2 Engine 01 — Market Regime

New result fields: `macro_trend` (`up`/`down`/`flat`/`unknown`), `macro_ema`,
`spread_state` (`normal`/`abnormal`/`missing`/`no_baseline`), `spread_ratio`,
`spread_median`. `regime.macro_conflict(macro_trend, direction)` returns True
when a trend claim opposes a known macro trend.

### 13.3 Engine 02 — Market Value

New result fields: `acceptance` (0..1, unsigned), `directional_bias`
(`above`/`below`/`none`), `component_scores` (tuple of `(name, score)` in
`accept, distance, slope, continuity, zone` order) and `weights_applied`
(normalized weights). `vas` keeps its meaning: signed acceptance in `[-1, +1]`.

### 13.4 Engine 03 — Structural Intelligence

```python
@dataclass(frozen=True)
class StructureEvent:
    ...
    parent_structure_id: str | None = None   # LEG-<start>-<end>
    swing_id: str | None = None              # swing whose level was broken

@dataclass(frozen=True)
class ImpulseLeg:
    leg_id: str
    direction: str                # up | down
    start_swing_id: str
    end_swing_id: str
    start_price: float
    end_price: float
    start_bar_index: int
    end_bar_index: int
    start_time: datetime
    end_time: datetime
    confirmation_time: datetime
    valid: bool = True
    invalidated_at: datetime | None = None
```

`StructureResult.parent_leg` carries the current leg (or None).
`parent_structure_id` is None when no validated leg exists. Engine version is
`1.1.0`.

### 13.5 Engine 04 — Location Intelligence

`Zone.role` is one of `entry_candidate`, `target_projection`,
`invalidation_risk`, `reference`. New result fields: `entry_zones`,
`target_zones`, `invalidation_zones`, `price_in_entry_zone`,
`price_in_invalidation_zone`, `entry_eligible`. `price_in_zone` covers entry
and target zones only; an invalidation zone never makes it true. Engine version
is `1.1.0`.

Downstream entry logic (PHASE 3) must use `entry_eligible` and
`price_in_entry_zone`, never `price_in_zone` alone.
