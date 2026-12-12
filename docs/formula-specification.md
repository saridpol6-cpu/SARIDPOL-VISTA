# Formula Specification

Version 1.0 — 2026-12-12T12:00:19+07:00 — PHASE 1 design. Not implemented.
All weights and thresholds are proposals. They need out-of-sample validation in
PHASE 4.

Notation: `O H L C` are open, high, low, close of a **closed** bar. `t` is the
bar index. `tf` is the timeframe. `eps = 1e-12` guards division by zero.

---

## 1. Heikin-Ashi (Engine 05)

```
HA_Close[t]      = (O[t] + H[t] + L[t] + C[t]) / 4
HA_Open[t]       = (HA_Open[t-1] + HA_Close[t-1]) / 2
HA_High[t]       = max(H[t], HA_Open[t], HA_Close[t])
HA_Low[t]        = min(L[t], HA_Open[t], HA_Close[t])
```

Seed for the first bar (`ha_seed` config):

- Option `synthetic` (default):
  `HA_Open[0] = (O[0] + C[0]) / 2`, `HA_Close[0] = (O+H+L+C)/4`,
  `HA_High[0] = max(H[0], HA_Open[0], HA_Close[0])`,
  `HA_Low[0] = min(L[0], HA_Open[0], HA_Close[0])`.
- Option `raw_close`:
  `HA_Open[0] = O[0]`, `HA_Close[0] = C[0]`, same high/low rule.

The seed is recorded in the feature output. A report must state which seed it
used. Results from different seeds are never compared directly.

Derived features:

```
HA_Range[t]      = max(HA_High - HA_Low, eps)
HA_Body[t]       = abs(HA_Close - HA_Open)
body_ratio       = HA_Body / HA_Range                     # 0..1
upper_wick_ratio = (HA_High - max(HA_Open, HA_Close)) / HA_Range
lower_wick_ratio = (min(HA_Open, HA_Close) - HA_Low) / HA_Range
direction        = +1 if HA_Close > HA_Open else (-1 if HA_Close < HA_Open else 0)
consecutive      = count of equal direction in the current run
body_change      = (HA_Body[t] - HA_Body[t-1]) / max(HA_Body[t-1], eps)
momentum         = clamp((HA_Close[t] - HA_Close[t-n]) / (n * ATR[t]), -1, +1)
persistence      = same_direction_bars / n                # 0..1
```

Rules: HA price is never a fill price. Only closed bars enter the calculation.
`n` comes from `candle.momentum_window` (default 5).

---

## 2. ATR (wildcard)

```
TR[t]  = max(H - L, abs(H - C[t-1]), abs(L - C[t-1]))
ATR[t] = EMA(TR, atr_period)[t]         # Wilder smoothing, alpha = 1/atr_period
```

Default `atr_period = 14`. The first value uses the simple mean of the first
`atr_period` true ranges.

---

## 3. EMA

```
alpha = 2 / (period + 1)
EMA[t] = alpha * C[t] + (1 - alpha) * EMA[t-1]
EMA[0] = C[0]
```

Stack used by the regime engine: `ema_fast` 20, `ema_slow` 50, `ema_trend` 200.

---

## 4. VWAP (Engine 02)

Session VWAP, typical price:

```
TP[t] = (H[t] + L[t] + C[t]) / 3
VWAP[t] = sum(TP * V over session up to t) / max(sum(V over session up to t), eps)
```

Daily VWAP resets at the session open defined in the symbol spec. Session VWAP
resets at each configured session start. Bars with `V == 0` are skipped, not
zero-filled.

### 4.1 Continuous (24/7) session profile

A crypto instrument has no closed window, so its spec carries one continuous
session (`continuous: true`, `day_from: 1`, `day_to: 7`) with an explicit
`reset_time` and `timezone`:

```
key(t) = (session_name, local_date(t) - 1 if local_time(t) < reset_time else 0)
```

The key covers every weekday, so a weekend never ends the VWAP and never leaves
a gap. The key changes once per day at `reset_time` in the session `timezone`,
not in the project timezone. BTCUSD uses 00:00 UTC (07:00 Asia/Bangkok).

Consequences, by design:

- `VWAP[t]` and `VAS` stay defined across Saturday and Sunday.
- `vwap_slope_atr[t]` is `None` for `k` bars after a daily reset, because a
  slope is never computed across a reset boundary. This is the only gap.
- Exchange instruments keep their windowed sessions: a moment outside the window
  still has no session key and publishes no VWAP.

---

## 5. Anchored VWAP (AVWAP)

```
AVWAP[t] = sum(TP * V for bars from anchor..t) / max(sum(V for bars from anchor..t), eps)
```

Valid anchors, in order of preference:

1. confirmed swing high/low (`swing_id`)
2. structure break confirmation bar (`event_id`)
3. session open

Rules:

- The anchor bar must be closed before the value is used.
- The anchor and the current bar must be on the same instrument and session
  rules.
- If the anchor is invalidated, the AVWAP is dropped, not recalculated from a
  different anchor silently.

---

## 6. VWAP slope

```
vwap_slope_atr[t] = (VWAP[t] - VWAP[t-k]) / (k * ATR[t])
```

Default `k = 10`. A value above `slope_flat_threshold` (default 0.05) counts as
rising; below `-0.05` as falling.

---

## 7. Value Acceptance Score (VAS)

Components, each normalized to `[0, 1]` before weighting:

```
c_accept   = closed_bars_on_side / window                     # 0..1
c_distance = 1 - min(abs(distance_atr) / distance_cap, 1)     # near value = high
c_slope    = 1 - min(abs(vwap_slope_atr) / slope_cap, 1)      # flat value = high
c_cont     = continuity_ratio                                 # share of bars moving away from VWAP
c_zone     = 1 - min(zone_transitions / zone_cap, 1)          # few flips = high
```

```
VAS_side = (w_accept * c_accept
          + w_distance * c_distance
          + w_slope * c_slope
          + w_cont * c_cont
          + w_zone * c_zone) / (sum of weights)

VAS = VAS_side * sign(price - VWAP)        # -1..+1
```

Default weights: `w_accept=0.30, w_distance=0.20, w_slope=0.20, w_cont=0.15,
w_zone=0.15`.

Defaults: `window=20`, `distance_cap=2.0` (ATR), `slope_cap=0.25`, `zone_cap=4`.

### 7.1 Acceptance score and directional bias are different quantities

Audit F-06: the five components measure *how strongly price is accepted at its
value area*. They do not measure direction. Direction comes only from the side
of price relative to VWAP. The engine publishes both:

```
acceptance      = clamp(sum(w_i * c_i) / sum(w_i), 0, 1)      # strength, 0..1
VAS             = acceptance * sign(price - VWAP)              # signed, -1..+1
directional_bias = above | below | none
```

What each component measures:

| Component | Meaning |
|---|---|
| `c_accept` | share of window bars closed on the tested side of VWAP |
| `c_distance` | closeness to VWAP in ATR units (high = at value) |
| `c_slope` | flatness of VWAP (high = value is not moving) |
| `c_cont` | share of bar pairs whose distance from VWAP grew (separation, an anti-chop term) |
| `c_zone` | few side flips inside the window (high = one stable value area) |

Weights are validated and normalized: every component key must exist, every
weight must be finite and `>= 0`, and the total must be `> 0`. A negative or
empty weight set is a `ConfigError` at load time and a `ValueError` in the
engine.

### 7.2 State rules

| Condition | State |
|---|---|
| `abs(VAS) <= balanced_band` (0.20) | `balanced` |
| `abs(distance_atr) <= 0.5` and `c_zone == 0` | `balanced` (price sits at value, no side persists) |
| `VAS >= +0.55` | `accepted_above` |
| `VAS <= -0.55` | `accepted_below` |
| otherwise | `rejected_*` (price is stretched from value) |

The second rule is new in `0.3.1`. A price that oscillates around VWAP has a
high acceptance score but no directional edge, so reporting `accepted_above`
would be misleading. Acceptance stays high; the state becomes `balanced`.

Expected behaviour by scenario (each has a regression test with a synthetic
fixture that is not used for tuning):

| Scenario | Expected |
|---|---|
| Trend away from value | `accepted_above`/`accepted_below`, `migration` rising/falling |
| Range around value | `balanced`, high acceptance, small `distance_atr` |
| Pullback through value | `directional_bias` flips, `VAS` changes sign, state is not `accepted_*` on the new side |
| Value rejection | `rejected_*`, `abs(distance_atr) > distance_cap`, `warn` reason |

Thresholds are unchanged proposals. They are not fitted, and the fixtures only
check documented behaviour.

---

## 8. Swing detection (Engine 03)

A bar `i` is a swing high when:

```
H[i] >  H[i-1] and H[i] >  H[i+1]
H[i] >= H[i-k] for all k in 1..left_bars
H[i] >= H[i+k] for all k in 1..right_bars
```

`left_bars = right_bars = swing_strength` (default 2). A swing is **confirmed**
only at bar `i + right_bars`; `confirmation_time` is the close time of that bar.
Wicks may break a level; only a close confirms it.

Higher highs / lower highs are compared between consecutive confirmed swings of
the same kind.

---

## 9. Fibonacci (Engine 04)

Anchor for an up leg: confirmed swing low `S1` to confirmed swing high `S2`
(`S2 > S1`).

```
Range = S2 - S1
Retracement level(r) = S2 - r * Range          r in {0.382, 0.500, 0.618, 0.786}
Extension level(e)   = S2 + (e - 1) * Range    e in {1.272, 1.618}
```

For a down leg the signs invert. Zone half-width is `zone_width_atr * ATR`
(default 0.25), so a level `L` becomes `[L - w, L + w]`.

### 9.1 The parent impulse leg (audit F-04)

Engine 04 never picks swings by bar order. Engine 03 publishes
`StructureResult.parent_leg` as an `ImpulseLeg`:

```
ImpulseLeg(leg_id, direction, start_swing_id, end_swing_id,
           start_price, end_price, start_bar_index, end_bar_index,
           start_time, end_time, confirmation_time, valid, invalidated_at)
```

Engine 03 builds it from the newest swing and the nearest opposite swing before
it, and rejects a leg that contradicts the current labels (a lower high for an
up leg, a higher low for a down leg). Engine 04 rejects the leg, with a `block`
reason and no zones, when any of these is true:

| Check | Reason code |
|---|---|
| no leg | `LOCATION_NO_PARENT_LEG` |
| direction is not `up`/`down` | `LOCATION_LEG_DIRECTION_INVALID` |
| prices contradict the direction | `LOCATION_LEG_PRICE_ORDER_INVALID` |
| a swing ID is not in the current structure | `LOCATION_LEG_SWING_UNKNOWN` |
| leg prices differ from the swing prices | `LOCATION_LEG_SWING_MISMATCH` |
| swing kinds contradict the direction | `LOCATION_LEG_SWING_KIND_INVALID` |
| `confirmation_time > decision_time` | `LOCATION_LEG_NOT_CONFIRMED` |
| the leg end bar is not closed at the decision time | `LOCATION_LEG_FUTURE_BARS` |
| age above `max_leg_age_bars` (200) | `LOCATION_LEG_STALE` |

An invalidated leg (a close beyond its origin) still returns its zones for risk
display, but every zone is inactive, `price_in_zone` is `False` and
`entry_eligible` is `False` (`LOCATION_ZONE_INVALIDATED`).

### 9.2 Zone roles (audit F-02)

| Zone type | Role | May be an entry? |
|---|---|---|
| `retracement`, `pullback` | `entry_candidate` | yes |
| `extension` | `target_projection` | no |
| `invalidation` | `invalidation_risk` | **never** |
| `structure` | `reference` | no |

```
price_in_zone             = an active zone of type entry or target holds price
price_in_entry_zone       = an active zone of type retracement or pullback holds price
price_in_invalidation_zone = an active invalidation zone holds price
entry_eligible            = leg valid and structure confirmed and price in an entry zone
```

The entry whitelist is a tuple of type names in `location.py`, so a new zone type
cannot become an entry zone by accident.

Adaptive width: multiply `w` by `1 + volatility_factor`, capped by
`zone_width_max_atr` (default 0.75) in a high-volatility state.

Validity rule: a retracement zone is invalid when a closed bar closes beyond
`S1` (for an up leg) or beyond `S2` in the opposite direction after an
extension target is reached.

---

## 10. Regime scoring (Engine 01)

Evidence families, each gives a score in `[-1, +1]`:

```
s_trend  = tanh((EMA_fast - EMA_slow) / ATR) * w_ema
s_slope  = tanh(vwap_slope_atr * 5) * w_slope
s_struct = +1 if HH/HL, -1 if LH/LL, 0 if mixed, times w_struct
s_ha     = HA persistence with sign of direction, times w_ha
```

```
trend_score = sum(s_*) / sum(weights)
trend_strength = round(100 * abs(trend_score))
```

Classification:

| Condition | Regime |
|---|---|
| `abs(trend_score) >= regime_trend_threshold` (0.45) and 3+ families agree | `trend_up` / `trend_down` |
| `ATR[t] / ATR_mean(50) >= volatility_expansion_ratio` (1.6) | `volatility_expansion` |
| no family reaches `0.25` and price stays inside the value band | `range` |
| score sign changed within `transition_lookback` (5) bars | `transition` |
| ATR > `abnormal_atr_multiple` (4x mean) or spread >= `abnormal_spread_multiple` (5x median) | `abnormal` |

Default weights: `w_ema=0.30, w_slope=0.25, w_struct=0.30, w_ha=0.15`.

### 10.1 Spread anomaly (audit F-05)

```
baseline  = median(last spread_baseline_bars samples of spread.history, ignoring None)
ratio     = spread.current / baseline        (only when baseline > 0)
spread_state = abnormal if ratio >= abnormal_spread_multiple else normal
```

- Data source: `MarketContext.spread` (`SpreadSnapshot`). It holds the current
  spread in price units and the spread of earlier closed bars. In backtest it
  comes from the configured spread model; in paper/live it comes from the tick
  feed. Source name is carried in `SpreadSnapshot.source`.
- Baseline window: `regime.spread_baseline_bars` (60), minimum samples
  `regime.spread_baseline_min_samples` (20). Fewer samples give
  `spread_state = "no_baseline"` and no verdict.
- `spread.current is None` (or no `SpreadSnapshot` at all) gives
  `spread_state = "missing"` and a `warn` reason. Missing data is never normal.
- The spread test and the ATR test are independent. Each adds its own `block`
  reason (`REGIME_ABNORMAL`, `REGIME_ABNORMAL_SPREAD`), and both set
  `regime = abnormal`, `valid = False`.

### 10.2 EMA 200 macro trend (audit item)

```
macro_ema[t]  = EMA_close(200)[t]
macro_trend   = up   if close[t] > macro_ema[t]
                down if close[t] < macro_ema[t]
                flat if equal
                unknown if fewer than 200 closed bars
```

A trend claim that opposes a known macro trend is downgraded to `transition`
(`REGIME_TREND_AGAINST_MACRO`, `warn`) and `trend_direction` becomes `none`.
`trend_strength` keeps the measured evidence. `regime.macro_trend_filter = false`
disables the downgrade. The EMA 200 also appears in
`invalidation_conditions`.

---

## 11. Entry triggers (Engine 06)

Mode A (proactive):

```
sweep_then_close_back = low[i] < swing_low and close[i] > swing_low
micro_shift_up        = close[i] > last_micro_high (M1/M5, confirmed)
tight_invalidation    = entry - invalidation <= max_risk_atr * ATR
failed_continuation   = body_ratio[i] < 0.3 after a break attempt
```

Mode B (confirmed):

```
first_directional = HA direction flips and body_ratio >= 0.45 on a closed bar
momentum_confirm  = momentum >= momentum_threshold (0.35)
micro_break       = close[i] > confirmed micro swing high
box_break_retest  = close beyond box, then close back inside tolerance
session_open      = first bar after session start with spread <= limit
```

All triggers run on closed bars. Each returns a `TriggerHit` with
`trigger_type`, `bar_close_time` and the values used.

---

## 12. Risk and reward (Engine 07)

```
risk_distance   = abs(entry_price - invalidation_price)
risk_money      = equity * risk_per_trade_pct
position_size   = risk_money / (risk_distance * value_per_price_unit)
value_per_price_unit = tick_value / tick_size * contract_size_factor
expected_reward = target_price - entry_price          (signed)
costs           = spread_cost + slippage_estimate + commission
rr_ratio        = expected_reward / max(risk_distance, eps)
net_rr          = (expected_reward - costs) / max(risk_distance + costs, eps)
```

Position size is rounded down to `volume_step` and clamped to
`[volume_min, volume_max]`. If the clamped size makes `risk_money` exceed
`risk_per_trade_pct`, the trade is rejected.

Minimum acceptance: `net_rr >= min_net_rr` (default 1.5).

---

## 13. Position metric helpers (backtest)

```
R_multiple      = (exit_price - entry_price) / risk_distance
MAE             = max adverse excursion in R
MFE             = max favourable excursion in R
expectancy      = win_rate * avg_win_R - loss_rate * avg_loss_R
profit_factor   = gross_profit / max(gross_loss, eps)
recovery_factor = net_profit / max(max_drawdown, eps)
sharpe          = mean(bar_returns) / std(bar_returns) * sqrt(periods_per_year)
sortino         = mean(bar_returns) / downside_deviation * sqrt(periods_per_year)
```

`periods_per_year` is derived from the timeframe and is recorded in the report.

---

## 14. Look-ahead prevention rules

1. A value at bar `t` may use bars `0..t` only.
2. Cross-timeframe reads use the last **closed** bar of the higher timeframe.
3. `available_time` gates the use of a bar, not just `close_time`.
4. Indicators that need `n` future bars (swings) report their confirmation time
   and are unavailable before it.
5. Every formula gets a test that feeds a known future spike and proves the
   value does not change before the spike bar closes.

---

## 15. Validation status

Every constant above is a **proposal**. Validation plan:
walk-forward on M5 BTCUSD, out-of-sample holdout, then parameter sensitivity.
No formula is claimed to be profitable. Results belong in
`research/reports/` (PHASE 4).
