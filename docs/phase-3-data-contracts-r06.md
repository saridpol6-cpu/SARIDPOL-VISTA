# SARIDPOL VISTA — PHASE 3 Data Contracts & Engine Specifications (R06)

**Revision:** R06  
**Date:** 2026-12-12T18:59:19+07:00 (`Asia/Bangkok`)  
**Baseline Commit:** `bad2bab8349ebd9c9501d596d80899dd71123464`  
**Status:** DESIGN PROPOSAL (Not Implemented — Documentation Only)

This document closes the contract gaps identified in R05 across Workstreams A–E without altering PHASE 2 (`0.3.1`) Engines 01–05 backward compatibility.

---

## 1. Workstream A — `SymbolSpec` and Instrument Metadata

### 1.1 Current State vs Gap
In `0.3.1`, `configs/symbols/BTCUSD.yaml` declares `digits`, `spread`, `commission`, and `swap`, and `src/saridpol_vista/data/symbols.py` lists them in `allowed`, **but silently discards them** before instantiating `SymbolSpec` (`src/saridpol_vista/data/models.py`).

### 1.2 Extended `SymbolSpec` Contract (Backward-Compatible)
All new fields carry explicit safe defaults (`None` / empty) so existing PHASE 2 tests constructing `SymbolSpec(...)` directly remain valid, while `parse_symbol_spec` populates and validates them when declared in YAML.

```python
@dataclass(frozen=True)
class SpreadSpec:
    model: str = "fixed"              # "fixed" | "variable"
    typical_points: int = 0           # reference points (>= 0); never treated as live market spread
    max_points: int = 0               # reference max points (>= typical_points)

@dataclass(frozen=True)
class CommissionSpec:
    model: str = "per_lot"            # "per_lot" | "percent"
    value: float = 0.0                # amount in commission_currency (per_lot) or % (percent), >= 0
    side: str = "round_turn"          # "per_side" | "round_turn"
    currency: str = ""                # defaults to SymbolSpec.currency when empty

@dataclass(frozen=True)
class SwapSpec:
    long_per_lot: float = 0.0         # daily rollover fee/credit in account/quote currency (sign allowed)
    short_per_lot: float = 0.0
    unit: str = "currency_per_lot_day"
    rollover_hour_utc: int = 0        # 0..23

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
    # --- R06 PHASE 3 additions (with safe defaults for PHASE 2 compatibility) ---
    digits: int | None = None
    point_size: float | None = None   # 10 ** (-digits) when digits given; distinct from tick_size
    spread: SpreadSpec | None = None
    commission: CommissionSpec | None = None
    swap: SwapSpec | None = None
```

### 1.3 Precision & Cost Semantics

| Concept | Definition | Rules & Edge Cases |
|---|---|---|
| `digits` | Decimal display precision of quote prices (e.g., `2` for `BTCUSD` -> `0.01`). | Must be `int` in `0..10` when provided. Not inferred if `None`. |
| `point_size` | Minimum quote increment `10 ** (-digits)` used by `spread_points` and `slippage_points`. | Distinct from `tick_size` (e.g., an instrument may have `digits=2`, `point_size=0.01`, `tick_size=0.05` or `tick_size=0.01`). Must be `> 0` and finite. |
| `tick_size` / `tick_value` | Minimum price movement & money value of one tick per 1.0 lot (`value_per_price_unit = tick_value / tick_size * contract_size`). | Both must be `> 0` and finite (note: `tick_value` validation should reject `<= 0` in PHASE 3 because `risk_money / (risk_distance * value_per_price_unit)` divides by it). |
| `spread` (Static vs Dynamic) | `SpreadSpec` in YAML is a **static reference** only. Dynamic market spread comes from `MarketContext.spread` (`SpreadSnapshot`, in **price units**). | Never conflate `typical_points` with observed spread. Convert points to price via `points * point_size`. If `paper`/`live` has no `SpreadSnapshot.current`, Engine 07/08 **fail closed** (reject/block). |
| `commission` | `CommissionSpec`: `per_lot` (`value * lots`, multiplied by `2` if `side == "per_side"` else `1` for `round_turn`) or `percent` (`notional * value / 100.0`). | `value >= 0`, finite. Missing currency falls back to `SymbolSpec.currency`; currency mismatch against account currency must fail closed unless conversion is provided (v1 BTCUSD uses `USD`). |
| `swap` | Rollover holding cost (`long_per_lot` / `short_per_lot`) per day when position crosses `rollover_hour_utc`. | Ignored for pre-trade R:R if holding horizon < rollover; tracked during `PositionState` management and backtest if held across rollover. |
| `stop_level` / `freeze_level` | Broker minimum distance from market to pending/SL/TP. | **Deferred to PHASE 6** MT5 adapter (`DEC-14`); Engine 07 requires `risk_distance > 0` and `tick_size` alignment. |

### 1.4 Fail-Closed Rules for Missing Risk-Critical Metadata
- If `digits` is `None` when `slippage_points` or `spread_points` > 0 must be converted to price: raise `ConfigError` at startup or `DataIntegrityError` in Engine 07/08 (never guess `digits = 2` or `point_size = tick_size` silently).
- If `tick_value <= 0` or `volume_step <= 0` or `volume_min <= 0`: reject in `SymbolSpec.__post_init__` with `DataIntegrityError` (mapped to `ConfigError` by `parse_symbol_spec`).
- Existing `MarketContext` / `SymbolSpec` consumers in PHASE 2 require zero code changes.

---

## 2. Workstream B — Multi-Timeframe `SetupOrchestrator`

### 2.1 Six-Timeframe Responsibility Matrix

| TF Role | Default TF (`configs/default.yaml`) | Responsibility | Min Warm-up Closed Bars | Engines Evaluated | Outputs Consumed Downstream | Stale / Missing Policy |
|---|---|---|---|---|---|---|
| `macro` | `D1` | Macro trend & volatility context (`EMA200` + regime) | `202` (or `max(ema_slow+2, atr+3, slope+3)` with `macro_trend="unknown"` below `ema_trend`) | Engine 01 (`macro`) | `macro_trend`, `regime`, `volatility_state` | If `macro` missing or stale: warn + `macro_trend="unknown"` (or fail closed if strict policy selected); never fabricate D1 bar. |
| `structure` | `H4` | Major structural bias & parent leg | `max(2*swing_strength+3, atr+2)` | Engine 03 (`H4`) | Major `direction`, `active_structures`, `INVALIDATION` | Missing/stale `H4` -> `WAIT` (`ORCH_HTF_MISSING` / `ORCH_HTF_STALE`). |
| `context` | `H1` | Directional regime & value context | `max(ema_slow+2, value.window+2, atr+3)` | Engine 01 (`H1`), Engine 02 (`H1`) | Primary `RegimeResult` (`regime`, `spread_state`), H1 `ValueResult` (`vas`, `migration`) | Missing/stale `H1` -> `WAIT`; `regime.valid=False` -> `WAIT`/`NO_TRADE`. |
| `setup` | `M15` | Setup structure & Fibonacci location zones | `max(2*swing_strength+3, atr+2)` | Engine 02 (`M15`), Engine 03 (`M15`), Engine 04 (`M15`) | `StructureResult`, `parent_leg`, `LocationResult` (`entry_eligible`, `entry_zones`, `target_zones`, `invalidation_zones`) | Unconfirmed structure -> `WAIT`; invalid/stale leg -> `NO_TRADE`. |
| `entry` | `M5` | Primary decision bar & Mode A/B entry confirmation | `max(candle.momentum_window+1, atr+2, value.window+2)` | Engine 05 (`M5`), Engine 02 (`M5`), Engine 06 (`M5`), Engine 07 (`plan`, `manage`) | `CandleResult`, `EntryResult`, `TradePlan`, `ManagementDecision` | Primary clock for PHASE 3 `on_bar`. Missing/gap -> `DataIntegrityError` -> block symbol. |
| `execution` | `M1` | Execution-trigger research / fine micro-structure | `max(candle.momentum_window+1, structure.needed)` | Optional Engine 05/06 micro-check (research) | Micro swing / tight invalidation refinement only when supplied | **Optional in PHASE 3** (`DEC-07`). Missing `M1` does not block `M5` Mode B setups; broker execution deferred to PHASE 6. |

### 2.2 Synchronization, Anti-Look-Ahead & Recompute Rules
1. **Closed-Bar & Availability Gate (INV-02):** For every timeframe view `tf` in `ctx.timeframes`, `usable_bars(view, ctx.decision_time)` keeps only bars where `bar.close_time <= ctx.decision_time` AND `bar.available_time <= ctx.decision_time`. Forming bars are ignored for all calculations.
2. **Higher-TF Precedence (`SPEC_V1` §6):** A higher timeframe `H` (`D1 > H4 > H1 > M15 > M5 > M1`) may contribute to a lower-TF `L` decision at `decision_time` only using `H`'s latest closed bar with `H.close_time <= decision_time` and `H.available_time <= decision_time`.
3. **Stale-Data Policy:** A timeframe `tf` is **stale** if `decision_time - latest_usable_bar.close_time > max_staleness(tf)` (where default `max_staleness(tf) = 2 * timeframe_minutes(tf)` for continuous 24/7 sessions, or session-aware window for exchange sessions). Stale `H1`/`M15`/`M5` transitions active setups to `WAIT` (never fires new entries); existing open positions continue management/invalidation checks via broker/price feed rules.
4. **Recompute Triggers:**
   - On each newly closed `M5` bar: run full pipeline (`E01..E05` -> `SetupOrchestrator` transition -> `E06` -> `E07` -> `E08`) and run `E07.manage()` for any open position.
   - On higher-TF close (`M15`, `H1`, `H4`, `D1`): update cached/deterministic HTF snapshot key; no entry triggers fire solely on HTF without `M5` alignment.
   - On timer (`on_timer(now)`): check `setup_ttl_bars` expiry (`EXPIRED`) and `time_exit_bars` / `order_timeout_s` (`DEGRADED` / state query), never using wall-clock inside Core calculations (`now` passed explicitly).
5. **Orchestrator Contracts:**

```python
@dataclass(frozen=True)
class OrchestratorSnapshot:
    snapshot_id: str                 # SHA-256 over config_hash, symbol, mode, decision_time, per-TF input_snapshot_id
    config_hash: str
    symbol: str
    decision_time: datetime          # UTC
    timeframe_snapshot_ids: tuple[tuple[str, str], ...]

@dataclass(frozen=True)
class SetupEvent:
    event_id: str                    # deterministic UUIDv5 / SHA-256 prefix
    idempotency_key: str             # SHA-256(symbol|mode|decision_time|setup_id|to_state)
    setup_id: str
    previous_state: str
    new_state: str
    event_time: datetime
    confirmation_time: datetime
    reasons: tuple[Reason, ...]
    snapshot_id: str
    payload: Mapping[str, Any]
```

- **Isolation:** `SetupOrchestrator` lives in Strategy Layer (`src/saridpol_vista/strategy/orchestrator.py`), imports `core`, `store`, and `persistence` interfaces only; zero MT5 or HTTP imports.

---

## 3. Workstream C — Engine 06: Entry Intelligence

### 3.1 Interface & Output Contract
Module (planned PHASE 3): `src/saridpol_vista/core/engines/entry.py` (`ENGINE_ID = "E06"`, `ENGINE_VERSION = "1.0.0"`).

```python
@dataclass(frozen=True)
class TriggerHit:
    trigger_type: str
    mode: str                        # "A_proactive" | "B_confirmed"
    side: str                        # "buy" | "sell"
    bar_close_time: datetime
    trigger_price: float             # closed-bar reference price (never HA price)
    invalidation_price: float
    metrics: tuple[tuple[str, float], ...]
    reasons: tuple[Reason, ...]

@dataclass(frozen=True)
class EntryCandidate:
    candidate_id: str                # deterministic from setup_id + trigger_type + bar_close_time
    setup_id: str
    mode: str                        # immutable after creation (INV-09)
    side: str                        # "buy" | "sell"
    setup_family: str                # e.g. "failed_continuation" | "box_break_retest" | "session_open" | ...
    trigger_type: str
    trigger_time: datetime           # closed-bar time
    confirmation_time: datetime
    entry_price: float               # executable reference close/ask/bid basis; never HA
    invalidation_price: float
    location_zone_id: str
    confidence: float                # 0..1 deterministic evidence ratio (NOT win probability)
    expires_at_bar_index: int        # created_bar_index + EntryConfig.setup_ttl_bars
    evidence: tuple[Reason, ...]

@dataclass(frozen=True)
class EntryResult(EngineResult):
    timeframe: str
    mode: str
    status: str                      # "TRIGGERED" | "WAIT" | "NO_TRADE" | "EXPIRED"
    candidate: EntryCandidate | None
    triggers_evaluated: tuple[str, ...]
    triggers_fired: tuple[TriggerHit, ...]
```

### 3.2 Concept Separation (Mandatory)
- **Entry Zone (Engine 04):** Price region `[lower_price, upper_price]` with `zone.role == "entry_candidate"` and `LocationResult.entry_eligible == True`.
- **Entry Trigger (Engine 06):** Pure closed-bar predicate `f(window, ...) -> TriggerHit | None` confirming price reaction inside/from an eligible entry zone.
- **Fill Price (Execution Layer / Simulator):** Determined only when `ExecutionPort` or Backtest Simulator executes an approved `OrderIntent` (e.g. `next_bar_open + slippage` or live bid/ask). Engine 06 never simulates fills and never uses Heikin-Ashi prices (`INV-08`).

### 3.3 Mode A Proactive vs Mode B Confirmed
| Aspect | `A_proactive` | `B_confirmed` (default in `configs/default.yaml`) |
|---|---|---|
| Prerequisite Gates | `Regime.valid` (`trend_up`/`trend_down`), `Location.entry_eligible`, `Structure.state in ("CLOSE_CONFIRMED", "STRUCTURE_CONFIRMED", "LOCATION_READY")` | Same + requires `Value.state` directional acceptance (`accepted_above`/`accepted_below` or aligned migration) and `Candle` directional/momentum confirmation |
| Trigger Families | `sweep_then_close_back`, `micro_shift`, `failed_continuation`, `tight_invalidation` | `first_directional`, `momentum_confirm`, `micro_break`, `box_break_retest`, `session_open` |
| Confirmation Timing | Earlier entry at liquidity sweep / failed continuation within entry zone | Waits for HA directional close / momentum / retest confirmation |
| Expiry & Risk Handoff | Expires after `entry.setup_ttl_bars` (default 12); `tight_invalidation` must satisfy `abs(entry_price - invalidation_price) <= entry.max_risk_atr * ATR` | Expires after `entry.setup_ttl_bars`; same `max_risk_atr` cap before Engine 07 handoff |

### 3.4 Trigger Parameter Bindings (`PROPOSAL — REQUIRES PHASE 4 BACKTEST`)
Every literal from `docs/formula-specification.md` §11 is bound to named config fields:

| Setup Family / Trigger | Exact Pure-Function Rule (Buy Side; Sell Symmetrical) | Config Bindings (Proposed Defaults) | Missing Data / Fail-Closed |
|---|---|---|---|
| `failed_continuation` (Mode A) | Prior closed bar attempted break against parent trend inside entry zone; current closed bar shows `candle.body_ratio < failed_continuation_max_body_ratio` (`0.30`) and fails to extend beyond prior high/low (`close` back inside zone), with stop beyond extreme wick. | `entry.failed_continuation_max_body_ratio` (`0.30`, `[0.05..0.8]`), `entry.max_risk_atr` (`1.5`) | If `candle.valid=False` or `ATR <= 0` -> return `None` + `ENTRY_DATA_NOT_READY`. |
| `box_break_retest` (Mode B) | Consolidation box `[box_low, box_high]` over `box_lookback_bars` (`20`) with width `<= box_max_atr * ATR` (`2.5`); close breaks `box_high`, subsequent bar retests `[box_high - tol, box_high + tol]` (`tol = box_retest_tolerance_atr * ATR`, `0.25`) and closes back above `box_high`. | `entry.box_lookback_bars` (`20`), `entry.box_max_atr` (`2.5`), `entry.box_retest_tolerance_atr` (`0.25`) | If fewer than `box_lookback_bars + 2` closed bars -> return `None`. |
| `session_open` (Mode B) | Closed bar index within `session_open_window_bars` (`3`) bars after session/daily reset boundary (`sessions.session_key` change), price breaks opening range in trend direction, and `spread_in_atr <= risk.max_spread_atr` (`0.15`). | `entry.session_open_window_bars` (`3`), `risk.max_spread_atr` (`0.15`) | If `MarketContext.spread` is missing (`None`) in `paper`/`live` or session boundary unavailable -> fail closed (`None` + `ENTRY_SPREAD_REQUIRED`). |
| `first_directional` / `momentum_confirm` (Mode B) | `candle.direction == +1`, `candle.body_ratio >= candle.body_ratio_threshold` (`0.45`), `candle.momentum >= entry.momentum_threshold` (`0.35`). | `candle.body_ratio_threshold`, `entry.momentum_threshold` | `candle.valid=False` -> `None`. |
| `sweep_then_close_back` / `micro_shift` / `micro_break` | Uses confirmed `StructureEvent(kind="SWEEP")` or confirmed micro swing break within `entry.max_risk_atr * ATR`. | `entry.max_risk_atr` (`1.5`), `structure.swing_strength` | Unconfirmed micro swing -> `None`. |

### 3.5 Conflict Resolution & Duplicate Prevention
- If multiple triggers in the active mode fire on the same bar for the same `setup_id` and same `side`: select deterministic priority order (`box_break_retest > micro_break > momentum_confirm > first_directional > session_open` for Mode B; `sweep_then_close_back > micro_shift > failed_continuation` for Mode A) and record all fired triggers in `triggers_fired`.
- If opposing directional claims exist across Engines 01/02/03/04: return `status="WAIT"`, `candidate=None`, reason `ENTRY_DIRECTION_CONFLICT`.
- Duplicate prevention: a setup ID (`setup_id`) may emit at most one active `EntryCandidate`; re-evaluation on the same `decision_time` is idempotent via `candidate_id` and SQLite `UNIQUE(setup_id, decision_time, trigger_type)`.

---

## 4. Workstream D — Engine 07: Objective & Trade Management

### 4.1 Contracts (`src/saridpol_vista/core/engines/objective.py`, `ENGINE_ID = "E07"`, `1.0.0`)

```python
@dataclass(frozen=True)
class TargetLevel:
    rank: int                        # 1, 2, 3
    kind: str                        # "structural" | "risk_multiple"
    price: float                     # rounded to SymbolSpec.tick_size
    r_multiple: float
    fraction: float                  # planned exit fraction (0..1], sum <= 1.0

@dataclass(frozen=True)
class TradeCosts:
    spread_cost: float               # in account/quote money per 1.0 lot
    slippage_cost: float
    commission_cost: float
    total_cost: float
    cost_source: str                 # "market_spread" | "backtest_config" | "missing_blocked"

@dataclass(frozen=True)
class TradePlan:
    plan_id: str
    candidate_id: str
    symbol: str
    side: str
    entry_reference_price: float     # from EntryCandidate (close/executable side), never HA
    initial_stop: float              # rounded to tick_size on protective side
    invalidation_rule: str
    risk_distance: float             # abs(entry_reference_price - initial_stop) > 0
    targets: tuple[TargetLevel, ...]
    expected_reward: float           # abs(primary_target - entry_reference_price)
    rr_ratio: float
    costs: TradeCosts
    net_rr: float
    remaining_target_distance: float
    time_exit_at_bar: int            # entry_bar_index + management.time_exit_bars
    valid: bool
    reasons: tuple[Reason, ...]

@dataclass(frozen=True)
class PositionState:
    position_id: str
    setup_id: str
    plan_id: str
    symbol: str
    side: str
    requested_qty: float
    filled_qty: float
    remaining_qty: float
    entry_fill_price: float
    initial_stop: float
    active_stop: float
    highest_favorable_price: float   # tracked over closed bars since entry
    lowest_adverse_price: float
    realized_r: float
    executed_partial_stages: tuple[int, ...]
    breakeven_applied: bool
    trailing_active: bool
    bars_held: int
    status: str                      # "OPEN" | "BREAKEVEN_SET" | "PARTIALLY_CLOSED" | "TRAILING" | "CLOSED"

@dataclass(frozen=True)
class ManagementDecision:
    action: str                      # "hold" | "move_stop" | "take_partial" | "close" | "structure_exit" | "time_exit"
    new_stop: float | None
    close_qty: float                 # 0.0 unless take_partial/close/structure_exit/time_exit
    stage_index: int | None
    reasons: tuple[Reason, ...]
```

### 4.2 Formulas, Precision, Rounding & Edge Cases
1. **Risk Distance & Tick Alignment:**
   - `initial_stop` is placed at `candidate.invalidation_price` rounded **away from entry** (floor to `tick_size` for `buy`, ceil to `tick_size` for `sell`).
   - `risk_distance = abs(entry_reference_price - initial_stop)`. If `risk_distance <= EPS` or `risk_distance > entry.max_risk_atr * ATR` -> reject (`valid=False`, `OBJECTIVE_INVALID_RISK_DISTANCE`).
2. **Target Selection (`ObjectiveConfig.target_model`):**
   - `structural`: take active `LocationResult.target_zones` (`extension` 1.272, 1.618) in the trade direction sorted closest-first; if empty, fail (`valid=False`, `OBJECTIVE_NO_STRUCTURAL_TARGET`).
   - `risk_multiple`: compute `entry +/- r * risk_distance` for `ObjectiveConfig.risk_multiples` (`[1.0, 2.0, 3.0]`), rounded **conservatively toward entry** to `tick_size`.
   - `mixed`: merge structural targets + risk multiples sorted by distance, deduplicated within `0.25 * ATR`.
3. **Cost-Aware `net_rr`:**
   - Convert price-per-lot costs into price-equivalent units: `cost_price_eq = total_cost_per_lot / value_per_price_unit` (if `value_per_price_unit <= EPS` -> fail closed).
   - `net_rr = (expected_reward - cost_price_eq) / max(risk_distance + cost_price_eq, EPS)`.
   - Must satisfy `net_rr >= objective.min_net_rr` (default `1.5`), else `valid=False`, reason `OBJECTIVE_NET_RR_TOO_LOW` -> setup becomes `NO_TRADE`.
4. **Partial Close Rounding & Accounting:**
   - `raw_close = initial_filled_qty * stage.fraction` (or `remaining_qty * stage.fraction`? **Spec rule:** fraction of `filled_qty`, capped by `remaining_qty`, floored to `SymbolSpec.volume_step`).
   - Remainder `after_qty = remaining_qty - close_qty`.
   - If `close_qty < SymbolSpec.volume_min`: skip partial stage (record `MGMT_PARTIAL_BELOW_MIN_VOL` info reason) rather than sending invalid order.
   - If `0 < after_qty < SymbolSpec.volume_min`: close the entire `remaining_qty` (promote to full close) so no orphan sub-minimum position remains.
   - Each stage `stage_index` is recorded in SQLite `partial_close_events` (`UNIQUE(position_id, stage_index)`) for idempotency.
5. **Deterministic Stop Rules & Same-Bar Tie-Break:**
   - **Monotonic Stop Guard:** For `buy`, `new_stop > active_stop` strictly; for `sell`, `new_stop < active_stop` strictly. Never widen risk.
   - **Break-even:** When closed-bar `current_r >= management.breakeven_at_r` (`1.0`), move stop to `entry_fill_price` (+ cost offset if configured), state `BREAKEVEN_SET`.
   - **Trailing:** When `current_r >= management.trail_start_r` (`1.5`), `candidate_stop = price_reference -/+ management.trail_distance_r * risk_distance` (rounded to `tick_size`), applied only if stricter than `active_stop`.
   - **Same-Bar Stop & Target Hit:** If a single bar's `[low, high]` breaches both `active_stop` and a target/partial level, evaluate **stop-first (`close` at `active_stop`)** deterministically (`DEC-08`).
   - **Gap / Slippage:** If bar opens beyond `active_stop`, exit triggers at bar open (not stop price) in backtest/simulation; live execution delegates fill reporting to adapter.
   - **Structure / Time Exit:** If `management.structure_exit=True` and Engine 03 emits `INVALIDATION` against position side -> `structure_exit`; if `bars_held >= management.time_exit_bars` -> `time_exit`.

---

## 5. Workstream E — Engine 08: Portfolio Risk Supervisor

### 5.1 Highest-Authority Risk Gate Contract
Module (planned PHASE 3): `src/saridpol_vista/risk/supervisor.py` (`ENGINE_ID = "E08"`, `1.0.0`). **No component in Strategy, Execution, or Presentation may bypass or override an Engine 08 rejection.**

```python
@dataclass(frozen=True)
class OrderIntent:
    intent_id: str
    setup_id: str
    plan_id: str
    idempotency_key: str             # unique per setup/entry attempt
    symbol: str
    side: str                        # "buy" | "sell"
    entry_price: float
    stop_price: float
    net_rr: float
    spread_price: float | None
    atr: float
    decision_time: datetime
    config_hash: str

@dataclass(frozen=True)
class PortfolioState:
    equity: float                    # must be > 0; fail closed otherwise
    balance: float
    daily_realized_pnl: float        # reset at daily reset boundary
    daily_unrealized_pnl: float
    daily_high_equity: float
    peak_equity: float
    open_positions_count: int
    open_exposure_pct: float
    correlated_exposure_pct: float
    open_portfolio_risk_pct: float
    recent_order_keys: Mapping[str, datetime]   # idempotency/duplicate window lookup
    session_open: bool
    emergency_stop: bool
    health_state: str                # "READY" | "DEGRADED" | "RECONCILING" | "STARTING" | "SHUTTING_DOWN"

@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    failed_checks: tuple[str, ...]   # first failing check stops sequence (state-machines.md §4)
    position_size: float | None      # None / 0.0 when rejected
    risk_amount: float | None
    reservation_id: str | None       # created when approved=True
    limit_snapshot: Mapping[str, float]
    reasons: tuple[Reason, ...]
    decided_at: datetime
```

### 5.2 Exact 12-Gate Fail-Closed Sequence (`docs/state-machines.md` §4)
Evaluated strictly in order; **first failure stops evaluation** (`approved=False`, `position_size=None`):
1. `RISK_EMERGENCY_STOP` — `cfg.emergency_stop` or `portfolio.emergency_stop` or `portfolio.health_state != "READY"`.
2. `RISK_DUPLICATE_ORDER` — `intent.idempotency_key` already seen or same `(symbol, side)` within `cfg.duplicate_order_window_s`.
3. `MARKET_SESSION_CLOSED` — `not portfolio.session_open`.
4. `SPREAD_TOO_WIDE` — `intent.spread_price is None` (fail closed!) or `(intent.spread_price / max(intent.atr, EPS)) > cfg.max_spread_atr`.
5. `RISK_PER_TRADE_EXCEEDED` — size computed as `risk_money / (risk_distance * spec.value_per_price_unit)`, floored to `spec.volume_step`, clamped to `[volume_min, volume_max]`. Reject if `portfolio.equity <= 0`, `raw_size < spec.volume_min`, or `actual_risk_pct > cfg.risk_per_trade_pct`.
6. `DAILY_LOSS_LIMIT` — `(-portfolio.daily_realized_pnl / equity * 100) >= cfg.max_daily_loss_pct`.
7. `DAILY_DRAWDOWN_LIMIT` — `((daily_high_equity - equity) / daily_high_equity * 100) >= cfg.max_daily_drawdown_pct`.
8. `MAX_DRAWDOWN_LIMIT` — `((peak_equity - equity) / peak_equity * 100) >= cfg.max_total_drawdown_pct`.
9. `MAX_OPEN_POSITIONS` — `(portfolio.open_positions_count + active_reservations_count) >= cfg.max_open_positions`.
10. `AGGREGATE_EXPOSURE_LIMIT` — projected `open_exposure_pct + new_notional_pct > cfg.max_aggregate_exposure_pct`.
11. `CORRELATED_EXPOSURE_LIMIT` — projected `correlated_exposure_pct + new_notional_pct > cfg.max_correlated_exposure_pct`.
12. `PORTFOLIO_RISK_LIMIT` — projected `open_portfolio_risk_pct + actual_risk_pct > cfg.max_portfolio_risk_pct`.

*(Plus pre-gate validation: `net_rr < objective.min_net_rr` or missing `SymbolSpec` precision -> fail closed before sizing.)*

### 5.3 Risk Reservation & Execution Boundary
- **Before Execution (`RISK_APPROVED`):** Engine 08 writes a `RiskReservation` (`status="RESERVED"`, `reserved_risk_pct`, `reserved_notional_pct`) in the same SQLite transaction as the `RiskDecision`.
- **On Fill (`POSITION_ACTIVE`):** Reservation transitions to `COMMITTED`, linked to `position_id`. On partial fill, reserved size adjusts to `filled_qty`.
- **On Rejection / Timeout-Confirmed-Unfilled / Expiry / Cancel:** Reservation transitions to `RELEASED` with reason, freeing capacity immediately.
- **Boundary:** PHASE 3 covers `Engine 08` + `ExecutionPort` protocol + in-memory `FakeBroker` test double for T09–T11; PHASE 5 adds full paper-trading runner; PHASE 6 adds Windows-only MT5 adapter (`allow_live=False` by default).
