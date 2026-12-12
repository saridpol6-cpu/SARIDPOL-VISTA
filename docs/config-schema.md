# Configuration Schema

Version 1.0 — 2026-12-12T12:00:19+07:00 — PHASE 1 design. The loader is not
implemented yet. Reference instance: `configs/default.yaml`.

## 1. Rules

- Format: YAML. Encoding UTF-8. Keys in `snake_case`.
- No secret in any config file. Secrets come from `.env` only.
- No absolute machine path. Paths are relative to the project root.
- Unknown keys are an error (`ConfigError`), not a warning.
- Every value has a type, a range and a default.
- A run records the resolved configuration hash in its report.

## 2. Top-level schema

```yaml
version: int                 # required, schema version, currently 1
mode: enum                   # backtest | paper | live
timezone: str                # required, "Asia/Bangkok"
logging: Logging             # required
data: Data                   # required
symbol: Symbol               # required
timeframes: Timeframes       # required
indicators: Indicators       # required
candle: Candle               # required
regime: Regime               # required
value: Value                 # required
structure: Structure         # required
location: Location           # required
entry: Entry                 # required
objective: Objective         # required
management: Management       # required
risk: Risk                   # required
execution: Execution         # required
backtest: Backtest           # optional, required when mode = backtest
dashboard: Dashboard         # optional
```

## 3. Field reference

### Logging
| Field | Type | Default | Range |
|---|---|---|---|
| `level` | enum | `INFO` | DEBUG, INFO, WARNING, ERROR |
| `max_file_mb` | int | 10 | 1-200 |
| `rotate_count` | int | 3 | 1-20 |
| `console` | bool | true | |

### Data
| Field | Type | Default | Notes |
|---|---|---|---|
| `source` | enum | `csv` | csv, sqlite, mt5 |
| `dir` | str | `./data/history` | relative path |
| `max_bars_in_memory` | int | 5000 | per timeframe, 500-100000 |
| `reject_gaps` | bool | true | missing bar blocks the symbol |
| `duplicate_policy` | enum | `error` | error, drop |

### Symbol
| Field | Type | Default | Notes |
|---|---|---|---|
| `name` | str | `BTCUSD` | canonical |
| `aliases` | list[str] | `["BTCUSDm"]` | broker aliases |
| `spec_file` | str | `configs/symbols/BTCUSD.yaml` | runtime specs |

### Timeframes
| Field | Type | Default |
|---|---|---|
| `macro` | enum | `D1` |
| `structure` | enum | `H4` |
| `context` | enum | `H1` |
| `setup` | enum | `M15` |
| `entry` | enum | `M5` |
| `execution` | enum | `M1` |

### Indicators
| Field | Type | Default | Range |
|---|---|---|---|
| `atr_period` | int | 14 | 2-200 |
| `ema_fast` | int | 20 | 2-200 |
| `ema_slow` | int | 50 | 5-400 |
| `ema_trend` | int | 200 | 20-1000 |
| `vwap_session_reset` | enum | `session` | session, day, none |
| `vwap_slope_lookback` | int | 10 | 2-100 |

### Candle
| Field | Type | Default | Range |
|---|---|---|---|
| `ha_seed` | enum | `synthetic` | synthetic, raw_close |
| `momentum_window` | int | 5 | 2-100 |
| `body_ratio_threshold` | float | 0.45 | 0-1 |

### Regime
| Field | Type | Default |
|---|---|---|
| `trend_threshold` | float | 0.45 |
| `min_evidence_families` | int | 3 |
| `volatility_expansion_ratio` | float | 1.6 |
| `transition_lookback` | int | 5 |
| `abnormal_atr_multiple` | float | 4.0 |
| `abnormal_spread_multiple` | float | 5.0 |
| `spread_baseline_bars` | int | 60 (2-5000) |
| `spread_baseline_min_samples` | int | 20 (1-5000, <= `spread_baseline_bars`) |
| `macro_trend_filter` | bool | true |
| `weights` | map[str,float] | `{ema:0.30, slope:0.25, struct:0.30, ha:0.15}` |

Weights must be present, finite and `>= 0`, and must sum to more than zero.
`indicators.ema_trend` (200) is consumed by this section as the macro trend.

### Value
| Field | Type | Default |
|---|---|---|
| `window` | int | 20 |
| `distance_cap_atr` | float | 2.0 |
| `slope_cap` | float | 0.25 |
| `zone_cap` | int | 4 |
| `accept_threshold` | float | 0.55 |
| `balanced_band` | float | 0.20 |
| `weights` | map[str,float] | `{accept:0.30, distance:0.20, slope:0.20, continuity:0.15, zone:0.15}` |

Weights must be present, finite and `>= 0`, and must sum to more than zero. They
are normalized before use (`docs/formula-specification.md` section 7.1).

### Structure
| Field | Type | Default |
|---|---|---|
| `swing_strength` | int | 2 |
| `confirm_bars` | int | 2 |
| `max_backtrack_bars` | int | 200 |
| `min_swing_atr` | float | 0.5 |
| `sweep_lookback` | int | 10 |

### Location
| Field | Type | Default |
|---|---|---|
| `retracement_levels` | list[float] | `[0.382, 0.5, 0.618, 0.786]` |
| `extension_levels` | list[float] | `[1.272, 1.618]` |
| `zone_width_atr` | float | 0.25 |
| `zone_width_max_atr` | float | 0.75 |
| `require_confirmed_structure` | bool | true |
| `max_leg_age_bars` | int | 200 (1-100000) |

### Entry
| Field | Type | Default |
|---|---|---|
| `allowed_modes` | list[str] | `["A_proactive", "B_confirmed"]` |
| `active_mode` | enum | `B_confirmed` |
| `max_risk_atr` | float | 1.5 |
| `momentum_threshold` | float | 0.35 |
| `setup_ttl_bars` | int | 12 |

### Objective
| Field | Type | Default |
|---|---|---|
| `target_model` | enum | `structural` | risk_multiple, structural, mixed |
| `risk_multiples` | list[float] | `[1.0, 2.0, 3.0]` |
| `min_net_rr` | float | 1.5 |
| `slippage_points` | int | 5 |

### Management
| Field | Type | Default |
|---|---|---|
| `breakeven_at_r` | float | 1.0 |
| `trail_start_r` | float | 1.5 |
| `trail_distance_r` | float | 0.5 |
| `partial_close` | list[map] | `[{at_r:1.0, fraction:0.5}]` |
| `time_exit_bars` | int | 288 |
| `structure_exit` | bool | true |

### Risk
| Field | Type | Default |
|---|---|---|
| `risk_per_trade_pct` | float | 0.5 |
| `max_daily_loss_pct` | float | 2.0 |
| `max_daily_drawdown_pct` | float | 3.0 |
| `max_total_drawdown_pct` | float | 10.0 |
| `max_open_positions` | int | 1 |
| `max_aggregate_exposure_pct` | float | 20.0 |
| `max_correlated_exposure_pct` | float | 10.0 |
| `max_portfolio_risk_pct` | float | 1.5 |
| `max_spread_atr` | float | 0.15 |
| `duplicate_order_window_s` | int | 30 |
| `emergency_stop` | bool | false |

### Execution
| Field | Type | Default |
|---|---|---|
| `adapter` | enum | `paper` | paper, mt5 |
| `order_timeout_s` | int | 10 |
| `retry_count` | int | 1 |
| `allow_live` | bool | false (must stay false until owner approval) |

### Backtest
| Field | Type | Default |
|---|---|---|
| `start` | date | required |
| `end` | date | required |
| `spread_model` | enum | `fixed` | fixed, variable |
| `spread_points` | int | 20 |
| `commission_per_lot` | float | 0 |
| `slippage_points` | int | 5 |
| `execution_delay_bars` | int | 1 |
| `partial_fill` | bool | false |
| `random_seed` | int | 42 |
| `walk_forward_windows` | int | 0 |
| `out_of_sample_pct` | float | 0.30 |

### Dashboard (PHASE 5)
| Field | Type | Default |
|---|---|---|
| `enabled` | bool | false |
| `host` | str | `127.0.0.1` |
| `port` | int | 8080 |
| `refresh_ms` | int | 1000 |

## 4. Validation example

```python
# PHASE 2 implementation sketch
def load_config(path: str) -> AppConfig:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    cfg = AppConfig.model_validate(raw)      # strict, extra = forbid
    if cfg.mode == "live" and not cfg.execution.allow_live:
        raise ConfigError("live mode requires execution.allow_live = true")
    if cfg.execution.allow_live:
        raise ConfigError("live execution is not implemented before PHASE 6")
    return cfg
```

## 5. Config hash

The resolved config is serialized with sorted keys, hashed with SHA-256 and
stored with every backtest report and every order intent. Two runs with
different hashes are never compared as if they were the same experiment.
