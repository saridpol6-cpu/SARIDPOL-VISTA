# SARIDPOL VISTA — Developer Handover (R05)

**Revision:** R05  
**Date:** 2026-12-12T18:08:48+07:00 (`Asia/Bangkok`)  
**Repository:** https://github.com/saridpol6-cpu/SARIDPOL-VISTA  
**Default Branch:** `main`  
**Audited HEAD (before R05 commit):** `76a9fcdaf3ace6d569ea0482f276173872e84b5e`

---

## 1. Project Purpose & Current Development Status

**SARIDPOL VISTA** (*Value Intelligence, Structure, Timing & Allocation*) is an original, deterministic, explainable quantitative trading intelligence system built around the principle: *Understand the Market. Validate the Structure. Control the Risk.*

| Item | Current Reality |
|---|---|
| Version | `0.3.1` |
| Completed Phases | **PHASE 1** (Specification) and **PHASE 2** (Core Intelligence + Audit Remediation F-01..F-06 + EMA 200) |
| Next Phase | **PHASE 3 — Entry & Risk** (**NOT STARTED**) |
| Implemented Runtime Code | Data models/validation, strict YAML config loader, in-memory `BarStore`, Indicator Core, **Engines 01–05**, `vista` CLI |
| Not Implemented | **Engines 06–08**, `SetupOrchestrator`, SQLite persistence, runtime logging, CSV/SQLite feed loader, backtest engine, benchmark harness, dashboard, paper trading, MT5 adapter, live trading |
| Live Trading | **Disabled and unimplemented.** Blocked in `config/loader.py` (`ConfigError`) and `execution.allow_live: false` |
| Readiness Verdict | **CONDITIONAL GO** (see [docs/phase-3-readiness-r05.md](phase-3-readiness-r05.md)) |

> **Do not assume unimplemented features exist.** If a module is not listed under `src/saridpol_vista/` in Section 3 below, it has not been written yet.

---

## 2. Verified Commit Checkpoints

| Role | Full Commit SHA | Summary |
|---|---|---|
| Audited Repository HEAD (before R05) | `76a9fcdaf3ace6d569ea0482f276173872e84b5e` | `docs: finalize R04 repository evidence audit` (CI `48958345400` `success`) |
| R03 Docs Finalization | `de06b442f71d4c46bc708a6378605d646c871cf5` | `docs: finalize cleanup R02 verification records` (CI `48957544765` `success`) |
| R02 Supply-Chain Sanitizer & Clean-Clone Target | `c47cd1def69a5469a4534426d72fb8ca81b9531e` | `fix: sanitize local paths from SBOM and license inventory (F-07)` (CI `48956842212` `success`; clean clone PASS) |
| Latest Engine / `src/` Code Commit | `96829e30b5737f7173bef436fdde34473dca0f57` | `fix: remediate PHASE 2 audit findings F-01 to F-06` (`src/` unchanged since this commit) |
| PHASE 2 Initial Engines 01–05 | `07a1d6f915890b77cf1d174bca8f896e566faac1` | `feat: complete PHASE 2 with engines 01-05 and a working CLI` |
| PHASE 1 Specification Baseline | `7c61444f65708eb2e6074e5ad51a3a23840ff3d0` | `docs: complete PHASE 1 specification for SARIDPOL VISTA` |

*Note:* A commit cannot embed its own SHA inside its own committed files. Always check `git log --oneline -5 origin/main` after fetching.

---

## 3. Architecture & Implemented Module Map

Architectural rule (`ARCHITECTURE.md`, `docs/architecture/components.md`): dependencies point strictly downward; **Core Domain never imports Data, Config, Execution, Persistence, Presentation, or MetaTrader5.**

```text
src/saridpol_vista/
├── __init__.py                 # __version__ = "0.3.1", __phase__
├── __main__.py                 # CLI entry point: vista --version | --check-config
├── errors.py                   # SaridpolError, ConfigError, DataIntegrityError
├── timeutil.py                 # resolve_timezone() (fixed +07:00 / UTC fallback)
├── config/
│   ├── schema.py               # Single-source FieldSpec tables for 17 config sections
│   └── loader.py               # Strict YAML loader, range/cross-field checks, config_hash(), live blocker
├── data/
│   ├── models.py               # Frozen Bar, Session, SymbolSpec, TIMEFRAME_MINUTES
│   ├── symbols.py              # YAML symbol spec parser/loader (configs/symbols/*.yaml)
│   └── validation.py           # check_sequence(), closed-bar guards
├── store/
│   └── bar_store.py            # Bounded in-memory BarStore (closed bars, gap guard, duplicate policy)
└── core/
    ├── types.py                # BarLike, SessionLike protocols, EPS, clamp
    ├── models.py               # MarketContext, TimeframeView, SpreadSnapshot, Reason, EngineResult,
    │                           # SwingPoint, StructureEvent, ImpulseLeg, Zone, RegimeEvidence,
    │                           # CandleResult, ValueResult, StructureResult, RegimeResult, LocationResult,
    │                           # select_view(), usable_bars(), input_snapshot_id()
    ├── indicators/
    │   ├── atr.py              # Wilder ATR
    │   ├── ema.py              # Incremental EMA
    │   ├── heikin_ashi.py      # Heikin-Ashi (synthetic & raw_close seeds), momentum, persistence
    │   ├── sessions.py         # Exchange & continuous 24/7 session keys (crypto daily reset)
    │   ├── vwap.py             # Session VWAP, anchored VWAP, slope in ATR
    │   └── series.py           # Aligned indicator series & mean_of()
    └── engines/
        ├── regime.py           # Engine 01 (v1.1.0) — Market Regime + spread anomaly + EMA200 macro filter
        ├── value.py            # Engine 02 (v1.0.0) — Market Value (VAS, acceptance, directional_bias)
        ├── structure.py        # Engine 03 (v1.1.0) — Structural Intelligence (swings, BOS/CHOCH, ImpulseLeg)
        ├── location.py         # Engine 04 (v1.1.0) — Location Intelligence (Fib zones, roles, entry_eligible)
        └── candle.py           # Engine 05 (v1.0.0) — Candle & Momentum (HA features only, no fill price)
```

---

## 4. Engines 01–05 Summary & Entry Points

All five engines are deterministic library functions returning frozen `EngineResult` subclasses with Thai/English `Reason` tuples and a 16-char `input_snapshot_id`:

- **Engine 01 (`saridpol_vista.core.engines.regime.evaluate(ctx, cfg, indicators=None) -> RegimeResult`)**  
  Classifies `trend_up`, `trend_down`, `range`, `transition`, `volatility_expansion`, or `abnormal`. Enforces `min_evidence_families` agreement across EMA stack, VWAP slope, swing structure, and HA persistence; applies EMA 200 macro filter (`macro_conflict()`) and independent spread median anomaly checks.
- **Engine 02 (`saridpol_vista.core.engines.value.evaluate(ctx, cfg, indicators=None) -> ValueResult`)**  
  Computes session VWAP, anchored VWAP, VWAP slope, `vas` (`[-1, +1]`), unsigned `acceptance` (`[0, 1]`), `directional_bias`, value zones, and migration (`rising`/`falling`/`flat`). Validates/normalizes component weights via `normalized_weights()`.
- **Engine 03 (`saridpol_vista.core.engines.structure.evaluate(ctx, cfg, indicators=None) -> StructureResult`)**  
  Detects swings at confirmation bar `i + strength`, applies `min_swing_atr` noise filter, tracks `BOS`/`CHOCH`/`SWEEP`/`WICK_BREAK`/`FAILED_BREAK`/`INVALIDATION` with `parent_structure_id` & `swing_id`, emits `parent_leg: ImpulseLeg | None`, and manages structure state (`UNCONFIRMED` -> `VALUE_TRANSITION` -> `CLOSE_CONFIRMED` -> `STRUCTURE_CONFIRMED` / `INVALIDATED`).
- **Engine 04 (`saridpol_vista.core.engines.location.evaluate(ctx, structure, cfg, indicators=None) -> LocationResult`)**  
  Requires validated `structure.parent_leg` (checks swing IDs, direction, price order, confirmation time, closed bars, and `max_leg_age_bars`). Builds `entry_candidate`, `target_projection`, `invalidation_risk`, and `reference` zones; exposes `entry_eligible` and `price_in_entry_zone` (invalidation zones never count as entry candidates).
- **Engine 05 (`saridpol_vista.core.engines.candle.evaluate(ctx, cfg, indicators=None) -> CandleResult`)**  
  Computes Heikin-Ashi bars, body/wick ratios, consecutive count, body change, momentum, and persistence on closed bars. Never produces fill/entry/stop prices (INV-08).
- **CLI Entry Point (`saridpol_vista.__main__:main` / `vista`)**  
  `vista --version` and `vista --check-config PATH` (exit code `2` on `ConfigError`).

---

## 5. Setup, Configuration & Test Commands

Requires **Python 3.11+** and **Git 2.40+**.

```bash
git clone https://github.com/saridpol6-cpu/SARIDPOL-VISTA.git
cd SARIDPOL-VISTA
git fetch origin
git log --oneline -5 origin/main

python -m venv .venv
source .venv/Scripts/activate       # Windows Git Bash
# .venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate         # Linux / macOS

python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
cp .env.example .env
```

Verification commands:

```bash
python -m pytest
python -m pytest --cov=src/saridpol_vista/core --cov-report=term
python -m pytest --cov=src/saridpol_vista/core --cov=src/saridpol_vista/config --cov=src/saridpol_vista/data --cov=src/saridpol_vista/store --cov-report=term-missing
vista --version
vista --check-config configs/default.yaml
python scripts/sanitize_sbom.py --check
```

---

## 6. Environment Variables & Secret Rules

- Template: `.env.example` (variable names and placeholders only; never commit `.env`).
- Key variables: `VISTA_MODE=backtest`, `VISTA_LOG_LEVEL=INFO`, `VISTA_CONFIG=configs/default.yaml`, `VISTA_TIMEZONE=Asia/Bangkok`, `VISTA_DB_PATH=./var/vista.sqlite3`, `VISTA_DATA_SOURCE=csv`, `VISTA_DATA_DIR=./data/history`, `VISTA_ALLOW_LIVE_EXECUTION=0`.
- `MT5_LOGIN`, `MT5_PASSWORD`, `MT5_SERVER`, `MT5_TERMINAL_PATH` must remain blank until PHASE 6 owner-approved demo validation.
- **Rules (`SECURITY.md`):** Never commit credentials, tokens (`gho_`, `ghp_`, `sk-`), private keys, or `.env`. Never paste secrets in chat, commits, logs, or issues. Always scan diffs before committing.

---

## 7. CI Workflow & Verification

- Workflow file: `.github/workflows/ci.yml` (`contents: read`, runs on `push` to `main`, `pull_request`, and `workflow_dispatch` on `ubuntu-latest`, Python `3.11`).
- Steps: Checkout -> Setup Python -> `pip install -r requirements.txt` -> `pip install -e .` -> `pytest --junitxml=junit.xml --cov=...` -> `vista --version` & `vista --check-config configs/default.yaml` -> upload JUnit artifact.
- Inspect CI directly from GitHub:

```bash
gh run list --repo saridpol6-cpu/SARIDPOL-VISTA --limit 5
gh run view <run-id> --repo saridpol6-cpu/SARIDPOL-VISTA --json status,conclusion,headSha,jobs
```

---

## 8. Known Limitations & Technical Debt

1. **`SymbolSpec` drops cost/precision fields (`data/symbols.py`):** `digits`, `spread`, `commission`, and `swap` in `configs/symbols/BTCUSD.yaml` are accepted as keys by `parse_symbol_spec` but discarded before constructing `SymbolSpec`. Must be resolved before Engine 07/08.
2. **Missing mechanical architecture test:** `docs/architecture/components.md` mentions `tests/unit/test_architecture.py` (PHASE 2), which does not exist yet.
3. **No runtime logging or CSV/SQLite feed loader yet:** `logging` config is validated, and `research/README.md` specifies a CSV schema, but neither module is implemented yet.
4. **Stale `ARCHITECTURE.md` §6:** Still says `PHASE 1 documents only` (kept untouched during R05 scope; update when planning PHASE 3).
5. **No SQLite persistence specification yet:** Needed before implementing `SetupOrchestrator`, `SetupStore`, audit logs, and T11 restart recovery.
6. **Unused runtime dependencies:** `numpy` and `pandas` are declared in `requirements.txt`/`pyproject.toml` but not yet imported in `src/saridpol_vista/`.
7. **Packaging deprecation warning:** `pyproject.toml` `project.license` TOML table triggers a `setuptools` warning (deadline `2027-Feb-18`).
8. **Branch protection off:** `main` has no branch protection (`HTTP 404`); owner decision pending.
9. **Unvalidated strategy constants:** All thresholds/weights in `configs/default.yaml` and `docs/formula-specification.md` remain proposals pending PHASE 4 backtesting.

---

## 9. Implemented vs. Not Implemented / Planned

- **Implemented (`0.3.1`):** Data models & validation (`Bar`, `Session`, `SymbolSpec`), `BarStore` (in-memory), strict config loader + `config_hash`, Indicator Core (`ATR`, `EMA`, `SessionVWAP`, `anchored_vwap`, `HeikinAshi`), Engines 01–05, `vista` CLI, CI workflow, sanitized CycloneDX SBOM & license inventory, 150 passing tests.
- **Planned PHASE 3 (Next, NOT STARTED):** Engine 06 (Entry Intelligence: Mode A/B), Engine 07 (Objective & Trade Management), Engine 08 (Portfolio Risk Supervisor), `SetupOrchestrator`, SQLite persistence & audit log, T07–T11 tests.
- **Planned PHASE 4–6 (NOT STARTED):** CSV loader, replay clock, backtest simulator, walk-forward/Monte Carlo, benchmark harness (`W1`–`W6`), local dashboard & paper runner, MT5 Windows broker adapter, live trading (requires explicit owner approval + 20-day demo validation).

---

## 10. Safe Starting Point for the Next Developer

1. Fetch and check `origin/main` (`git fetch origin`, `git status`, `git log --oneline -5 origin/main`).
2. Read [docs/phase-3-readiness-r05.md](phase-3-readiness-r05.md) Sections 9–11 and obtain owner answers to the **6 Open Questions** in Section 10.
3. **Before writing Engine 06–08 code:**
   - Specify the SQLite persistence & idempotency schema (`setups`, `decisions`, `orders`, `positions`, `audit_log`) and `SetupStore` interface.
   - Resolve `SymbolSpec` retention of `digits`/`spread`/`commission`/`swap`.
   - Finalize `SetupOrchestrator` multi-timeframe feeding rules and Engine 06/07 exact trigger & partial-close/trailing math in `docs/engine-interfaces.md` and `docs/formula-specification.md`.
   - Add `tests/unit/test_architecture.py` to enforce Core Domain isolation mechanically.
4. Keep **PHASE 2 Engines 01–05** contracts backward-compatible (`ENGINE_VERSION` & `CHANGELOG.md` required for any behavior change), and never enable live trading or bypass Engine 08.
