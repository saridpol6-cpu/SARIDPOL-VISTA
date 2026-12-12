# SARIDPOL VISTA

**Value Intelligence, Structure, Timing & Allocation**

> Understand the Market. Validate the Structure. Control the Risk.

---

## 1. Project Overview

SARIDPOL VISTA is an original, explainable, testable and resource-efficient
quantitative trading system. It analyses market context before it produces any
trade setup.

Core decision principles:

- Context Before Signal
- Value Before Directional Commitment
- Structure Before Entry
- Location Before Execution
- Confirmation Before Commitment
- Risk Before Position Sizing
- Evidence Before Optimization

The system must never produce a signal from one indicator alone. Every decision
must carry a written reason, a timestamp and an audit trail.

## 2. Current Status

| Item | Value |
|---|---|
| Version | `0.3.0` (PHASE 2 complete) |
| Development phase | **PHASE 2 — Core Intelligence (COMPLETE)** |
| Next phase | PHASE 3 — Entry & Risk (not started) |
| Branch | `main` |
| Executable code | Engines 01-05, config loader, bar store, CLI |
| Live trading | **Not implemented. Not planned before PHASE 6.** |
| Last updated | 2026-12-12T12:44:51+07:00 (Asia/Bangkok) |

> Engines 01-05 exist and have tests. Engines 06-08, the backtest engine, the
> dashboard and the broker adapter do not exist yet. This README describes only
> behaviour that has a test.

## 3. Implemented Features

Implemented with unit tests:

- Shared errors: `ConfigError`, `DataIntegrityError` (`src/saridpol_vista/errors.py`).
- Market data models: `Bar`, `Session`, `SymbolSpec` with strict OHLC and time
  validation (`src/saridpol_vista/data/models.py`).
- Bar sequence validation: duplicate, gap, ordering and mixed-series checks.
- Symbol specification loader from YAML, no broker value in code.
- Closed-bar store with duplicate policy, gap guard and size limit.
- Strict configuration loader: unknown key is an error, type and range checks,
  cross-field checks, live mode blocked, SHA-256 config hash.
- Indicator Core: ATR (Wilder), EMA (incremental), session VWAP, anchored
  VWAP, VWAP slope, Heikin-Ashi with both seeds, momentum and persistence.
- **Engine 05 Candle & Momentum**: HA features, body/wick ratios, momentum,
  consecutive direction, persistence.
- **Engine 02 Market Value**: session and anchored VWAP, VWAP slope, value
  acceptance/rejection, migration, VAS in `[-1, +1]`.
- **Engine 03 Structural Intelligence**: confirmed swings with confirmation
  time, HH/HL/LH/LL, BOS, CHOCH, sweep, wick break, failed break, parent
  structure, invalidation, structure state machine. No look-ahead.
- **Engine 01 Market Regime**: trend up/down, range, transition, volatility
  expansion, abnormal market. At least three evidence families must agree.
- **Engine 04 Location Intelligence**: Fibonacci retracement and extension,
  adaptive pullback zone, structure zone, invalidation zone and invalidation
  rule per zone. Anchors are confirmed swings only.
- Every engine returns reasons in Thai and English plus an input snapshot hash.
- CLI: `vista --version`, `vista --check-config PATH`.

Delivered in PHASE 1 (documents only):

- Architecture specification: `docs/SARIDPOL_VISTA_SPEC_V1.md`
- System component diagram: `docs/architecture/components.md`
- Data flow diagram: `docs/architecture/data-flow.md`
- Engine interface definitions: `docs/engine-interfaces.md`
- State machine definitions: `docs/state-machines.md`
- Formula specification: `docs/formula-specification.md`
- Configuration schema: `docs/config-schema.md`, `configs/default.yaml`
- Functional test plan: `docs/test-plan.md`
- Resource benchmark plan: `docs/benchmark-plan.md`
- IP and dependency license report: `docs/license-report.md`
- Development roadmap: `docs/roadmap.md`
- Risk register: `docs/risk-register.md`

Not implemented (planned in later phases):

- Entry Intelligence (Engine 06), Objective & Trade Management (Engine 07)
- Portfolio Risk Supervisor (Engine 08) and SQLite persistence
- Backtest engine and metrics
- Dashboard and paper trading
- MT5 broker adapter

## 4. Architecture Overview

Eight engines, one immutable event pipeline, separate layers:

```
Engine 01  Market Regime
Engine 02  Market Value
Engine 03  Structural Intelligence
Engine 04  Location Intelligence
Engine 05  Candle & Momentum Intelligence
Engine 06  Entry Intelligence (Mode A Proactive / Mode B Confirmed)
Engine 07  Objective & Trade Management
Engine 08  Portfolio Risk Supervisor (highest authority)
```

Layers: Core Domain -> Data Layer -> Strategy Layer -> Risk Layer ->
Execution Layer -> Persistence Layer -> API Layer -> Presentation Layer.

The Core Domain never imports MT5. It must run in backtest, paper and live modes
without a broker connection. See `ARCHITECTURE.md` and
`docs/SARIDPOL_VISTA_SPEC_V1.md`.

## 5. Directory Structure

```
SARIDPOL-VISTA/
├── README.md              Project front page
├── CHANGELOG.md           Change history with test evidence
├── LICENSE                Proprietary, all rights reserved
├── NOTICE                 Third-party notices
├── CONTRIBUTING.md        How to contribute
├── SECURITY.md            Secret and vulnerability policy
├── ARCHITECTURE.md        Short architecture summary
├── pyproject.toml         Project and tool configuration
├── requirements.txt       Runtime and dev dependencies
├── .env.example           Environment variable names only
├── .gitignore
├── docs/                  Specifications and plans
│   └── architecture/      Diagrams
├── configs/               Reference configuration files
├── src/saridpol_vista/    core/ (models, engines, indicators), data/, config/, store/
├── tests/                 unit + regression tests for the implemented layers
├── benchmarks/            Benchmark harness (planned)
├── research/              Research notes and data procedures
├── scripts/               Setup and maintenance scripts
└── .github/workflows/     CI (planned)
```

## 6. Technology Stack (target)

| Area | Choice | Status |
|---|---|---|
| Language | Python 3.11 | Required |
| Numerics | NumPy, Pandas | Required |
| Storage | SQLite | Required |
| Tests | pytest, pytest-cov | Required |
| Config | PyYAML | Required |
| API | FastAPI | Optional, PHASE 5 |
| Chart | Lightweight web chart | Optional, PHASE 5 |
| Broker | MetaTrader5 (Windows only) | PHASE 6 |

No other framework will be added without a written reason in `CHANGELOG.md`.

## 7. Prerequisites

- Python 3.11 or newer
- Git 2.40 or newer
- OS: Windows 10/11 for MT5 work; research and backtest run on any OS
- Optional: MetaTrader 5 terminal (PHASE 6 only)

## 8. Installation

```bash
git clone https://github.com/saridpol6-cpu/SARIDPOL-VISTA.git
cd SARIDPOL-VISTA
python -m venv .venv
# Windows (Git Bash)
source .venv/Scripts/activate
# Linux / macOS
# source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

PHASE 1 has no runnable application. Installation only prepares the environment.

## 9. Environment Configuration

```bash
cp .env.example .env
```

Fill `.env` on your own machine. Never commit `.env`. Never share secrets in
issues, chat or commits. Variable names are listed in `.env.example`.

## 10. Run Instructions

Install the package once so the `vista` entry point exists:

```bash
pip install -e .
```

```bash
vista --version
vista --check-config configs/default.yaml
```

`--check-config` validates the file and prints the resolved config hash. It
exits with code `2` on a configuration error.

Engines are libraries at this phase:

```python
from saridpol_vista.core.engines import candle, value, structure, regime, location
from saridpol_vista.config import load_config
```

## 11. Test Instructions

The full plan is `docs/test-plan.md`. Implemented: tests T01-T06 plus
config-loader, indicator, determinism, CLI and regression tests.

```bash
pytest -q
pytest -q --cov=src/saridpol_vista/core --cov-report=term-missing
```

Real result on 2026-12-12T12:44:51+07:00 (Windows, Python 3.11.9):

```
91 passed in 0.42s
core/ coverage: 95.8% (1019/1064 statements)
all layers coverage: 90%
```

T07-T15 are **NOT RUN** because Engines 06-08 and the backtest do not exist
yet. No test result in this project is estimated.

## 12. Benchmark Instructions

Benchmark profiles and metrics are defined in `docs/benchmark-plan.md`.

```bash
python benchmarks/run_profile.py --profile LOW   # PHASE 4+
```

No benchmark has been run. All resource numbers in the plan are design targets,
not measured results.

## 13. Cross-Machine Development Guide

1. Install Git, Python 3.11 and a terminal (Git Bash on Windows).
2. Clone the official repository:
   `git clone https://github.com/saridpol6-cpu/SARIDPOL-VISTA.git`
3. Enter the folder and check the state: `git status`, `git log --oneline -5`.
4. Create and activate a virtual environment (Section 8).
5. Install dependencies: `pip install -r requirements.txt`.
6. Copy `.env.example` to `.env` and fill your own values.
7. Prepare local data as described in `research/README.md` (planned).
8. Install the package so the CLI exists: `pip install -e .`.
9. Run the tests: `pytest -q`.
10. Start work from the latest commit. Pull before you start, push after you
    finish.

Read `docs/dev-environment.md` for details and for the fresh-clone test record.

## 14. Known Limitations

- PHASE 2 is complete, but only through Engine 05. Engines 06-08 do not exist
  yet, so no trade setup, no order and no risk decision can be produced.
- The bar store is in memory only. SQLite persistence arrives in PHASE 3.
- Formula weights (VAS, regime thresholds) are proposals. They need
  out-of-sample validation in PHASE 4.
- Resource targets (idle RAM <= 150 MB, normal <= 350 MB, peak <= 500 MB, CPU
  <= 30% of one vCPU) are design targets. No measurement exists.
- MT5 is Windows-only, so live execution is limited to Windows.
- BTCUSD only for the first research scope.
- Fresh-clone portability is verified per push and recorded in
  `docs/dev-environment.md`.
- Heikin-Ashi values are features, never fill prices. Engine 05 exposes no
  entry, fill or stop field (`tests/unit/test_engine_candle.py`).
- The Fibonacci and regime parameters are unvalidated proposals. No backtest
  exists, so no performance claim is made.

## 15. Security Notes

- Never commit credentials, broker logins, API keys or account IDs to `.env`
  or to code.
- `.env`, `*.db`, logs and caches are ignored by `.gitignore`.
- Real-money execution is off by default and must be enabled by an explicit
  confirmation step. See `SECURITY.md` and `docs/risk-register.md` (R-01).
- If a secret reaches a commit, treat it as leaked: rotate it and tell the owner.
  Deleting the commit is not enough.

## 16. Documentation Map

| Document | Purpose |
|---|---|
| `ARCHITECTURE.md` | Short architecture summary |
| `docs/SARIDPOL_VISTA_SPEC_V1.md` | Full specification (main document) |
| `docs/engine-interfaces.md` | Engine input/output contracts |
| `docs/state-machines.md` | Setup, structure and position lifecycles |
| `docs/formula-specification.md` | All formulas and their parameters |
| `docs/config-schema.md` | Configuration file schema |
| `docs/test-plan.md` | Functional, unit and integration test plan |
| `docs/benchmark-plan.md` | Resource benchmark plan |
| `docs/license-report.md` | IP and dependency license audit |
| `docs/roadmap.md` | Phase roadmap and exit criteria |
| `docs/risk-register.md` | Risk register |

## 17. Reference

- Repository: https://github.com/saridpol6-cpu/SARIDPOL-VISTA
- Repository owner: `saridpol6-cpu`
- Project timezone: Asia/Bangkok (UTC+07:00)

**Build a system that understands the market before it trades.**
