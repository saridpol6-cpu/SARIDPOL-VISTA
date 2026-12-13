# SARIDPOL VISTA

**Value Intelligence, Structure, Timing & Allocation**

> Understand the Market. Validate the Structure. Control the Risk.

**Language / ภาษา:** English (`README.md`) | [ภาษาไทย (`README.th.md`)](README.th.md)

---

## 1. Project Overview

SARIDPOL VISTA is an original, explainable, testable and resource-efficient
quantitative trading system. Its **final deliverable** is a working,
MetaEditor-compiled **MetaTrader 5 Expert Advisor (`.mq5` / `.ex5`)** capable
of executing, modifying, and closing real trades through MT5 under risk
safeguards and explicit owner authorization (R08 delivered the first compiled
non-executing prototype `mt5/Experts/SARIDPOL_VISTA_R08.{mq5,ex5}`; MT5 Strategy
Tester has not run yet). It analyses market context before it produces any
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
| Version | `0.3.1` (R08 delivered Python vertical slice + compiled MT5 EA prototype; no live/demo orders) |
| Development phase | **PHASE 3 — Entry & Risk (IN PROGRESS: R08 vertical slice + R09 Strategy Tester prototype validation passed)** |
| Next milestone | Milestone D (prep) — Build Python Engines 01–08 ↔ MT5 replay/signal bridge (`R09-F01`–`F03` + Demo Forward Test pending) |
| Final product target | Compiled **MT5 Expert Advisor (`.mq5` / `.ex5`)** with risk-gated order execution & management (**prototype Strategy Tester PASS (non-executing); E01–E08 bridge NOT IMPLEMENTED**) |
| Branch | `main` |
| Executable code | Engines 01-08, `SymbolSpec` metadata, SQLite `OrderIntent` store, `ExecutionPort`/`FakeBroker`, `vista` CLI, `mt5/Experts/SARIDPOL_VISTA_R08.{mq5,ex5}` |
| Live trading | **Disabled and blocked by default (`allow_live: false`, `InpEnableExecution = false`). No live/demo orders sent.** |
| Latest repository HEAD | Latest verified repository state is recorded in GitHub commit history (`main`) |
| Latest runtime baseline (R08) | `d495613ac2eb1ad6e8868565e5f65a8cdb10fe48` (Python vertical slice + compiled MT5 EA prototype) |
| Latest documentation audit (R08.1) | `faf3cab0ed47e8c42d2c5a6cf27ad4f7bbc14254` (`docs: reconcile repository status after R08`) |
| Recorded test evidence (prior runs) | Clean clone `c47cd1d` (`150 passed`, 91% cov, `2026-12-12T16:17+07:00`); R08.1 local run (`170 passed in 3.02s`, 86% cov across 8 layers; not re-run in R08.2) |
| Latest verified CI run (R08.1) | GitHub Actions `.github/workflows/ci.yml`, Python 3.11: run `48981795964` (#12) **`success`** on `faf3cab` (prior R08 run `48976974223` **`success`** on `d495613`). CI does not prove MT5 Strategy Tester, broker connectivity, or profitability. |
| Owner decisions | **`DEC-01`–`DEC-04`: APPROVED (Option A, R08)**; `DEC-05` (branch protection) & `DEC-06` (`R-12`/`R-20`) remain unresolved |
| Handover & MT5 build | `docs/handover-r08.md`, `docs/handover-r08-1.md`, `docs/handover-r08-2.md`, `docs/handover-r09.md`, `docs/r09-strategy-tester-report.md`, `mt5/README.md` |
| SBOM | CycloneDX 1.6 JSON, `sbom/saridpol-vista.cdx.json`; sanitized license inventory `sbom/dependency-licenses.json` (`scripts/sanitize_sbom.py`) |
| Branch protection | Not configured (`protected: false`, `HTTP 404: Branch not protected`, rulesets `[]` re-verified `2026-12-13T16:33+07:00`). Settings are recommended in `CHANGELOG.md` and `DEC-05`, awaiting owner action. |
| Last updated | 2026-12-13T17:54:35+07:00 (Asia/Bangkok) |

> Engines 01-08, SQLite `OrderIntent` persistence, `ExecutionPort`/`FakeBroker`,
> and the compiled MT5 prototype (`mt5/Experts/SARIDPOL_VISTA_R08.{mq5,ex5}`)
> exist and pass synthetic unit/integration tests. In **R09**, the non-executing
> MT5 prototype passed headless **Strategy Tester** (30D & 90D, `BTCUSDm`, `M5`,
> `100%` history quality, `0` errors, `0` trades; see `docs/r09-strategy-tester-report.md`).
> The Python-to-MQL5 bridge, backtest engine, dashboard, interactive chart attach,
> Demo Forward Test, and live/demo broker execution are not yet implemented or run.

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
  acceptance/rejection, migration, VAS in `[-1, +1]`, plus a separate unsigned
  acceptance score and a directional bias label. Component weights are
  normalized and validated.
- **Engine 03 Structural Intelligence**: confirmed swings with confirmation
  time, HH/HL/LH/LL, BOS, CHOCH, sweep, wick break, failed break, parent
  structure and parent impulse leg with swing IDs, invalidation, structure
  state machine. The state is confirmed from the current swing sequence only.
  No look-ahead.
- **Engine 01 Market Regime**: trend up/down, range, transition, volatility
  expansion, abnormal market. At least three evidence families must agree.
  EMA 200 gives a macro-trend reading and filters counter-macro trends. Spread
  anomalies are detected against a median baseline, separately from ATR.
- **Engine 04 Location Intelligence**: Fibonacci retracement and extension,
  adaptive pullback zone, structure zone, invalidation zone and invalidation
  rule per zone. Zones are split into entry candidates, target projections and
  invalidation/risk zones. Anchors come only from a validated parent impulse
  leg.
- Considered a market data session model for crypto 24/7 instruments: one
  continuous session, daily reset at an explicit timezone (BTCUSD uses 00:00
  UTC). Exchange sessions keep their windowed behaviour.
- Every engine returns reasons in Thai and English plus an input snapshot hash.
- CLI: `vista --version`, `vista --check-config PATH`.

PHASE 2 audit remediation (`0.3.1`):

| Finding | Status | What changed |
|---|---|---|
| F-01 BTC 24/7 session VWAP | Fixed | Continuous session profile, explicit reset time zone/time, no weekend gap |
| F-02 Invalidation zone classification | Fixed | `Zone.role`, entry whitelist, `entry_eligible`, invalidation never counts as entry |
| F-03 Structure confirmation integrity | Fixed | Confirmation uses the current swing pair, BOS/CHOCH carry parent id and swing id |
| F-04 Fibonacci parent leg integrity | Fixed | `ImpulseLeg` from Engine 03, validated IDs, direction, time, age, invalidation |
| F-05 Abnormal spread detection | Fixed | `SpreadSnapshot` input, median baseline, missing spread reported as missing |
| F-06 VAS semantics | Fixed | Acceptance and directional bias separated, weights validated and normalized, scenario tests |
| EMA 200 | Fixed | Consumed as macro-trend evidence and a counter-trend filter with tests |

Repository integrity (cleanup R01/R02, documents and supply chain only — no
engine logic changed):

- GitHub Actions CI: `.github/workflows/ci.yml` runs the test suite, coverage
  and the CLI smoke tests on Python 3.11 for every push to `main`.
- CycloneDX 1.6 SBOM generated from the real development environment:
  `sbom/saridpol-vista.cdx.json` (local `file:///` source URI stripped).
- License inventory of the installed environment from `pip-licenses`:
  `sbom/dependency-licenses.json` (sanitized via `scripts/sanitize_sbom.py` to
  remove local absolute paths and bogus `.pyc` bytecode text).
- Automated hygiene test: `tests/unit/test_supply_chain.py` fails pytest/CI if
  machine-specific absolute paths reappear in `sbom/`.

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

Implemented in R08 (PHASE 3 vertical slice + MT5 prototype):

- **Engine 06 Entry Intelligence** (`src/saridpol_vista/core/engines/entry.py`):
  all 9 pure deterministic Mode A / Mode B trigger predicates with provisional
  research config thresholds (`PROPOSAL`).
- **Engine 07 Objective & Trade Management** (`src/saridpol_vista/core/engines/objective.py`):
  `plan()` (DEC-03 no-double-counting cost precedence, `net_rr`) and `manage()`
  (stop-first tie-break, `volume_step` rounding, monotonic stop guard).
- **Engine 08 Portfolio Risk Supervisor** (`src/saridpol_vista/risk/supervisor.py`):
  fail-closed `PortfolioState` and all 12 risk gates in exact
  `docs/state-machines.md` §4 order.
- **SQLite Persistence & Test Execution** (`src/saridpol_vista/persistence/sqlite_store.py`,
  `src/saridpol_vista/execution/{ports,fake_broker}.py`,
  `src/saridpol_vista/strategy/pipeline.py`): `OrderIntent` persist-before-submit,
  idempotency, restart reconciliation, deterministic test-only `FakeBroker`, and
  `scripts/run_vertical_slice_demo.py`.
- **MT5 EA Prototype** (`mt5/Experts/SARIDPOL_VISTA_R08.mq5`, compiled to
  `.ex5` with MetaEditor64 `5.0.0.6380`, `0 errors, 1 warning`): canonical
  `BTCUSD` alias resolution (`BTCUSDm`, etc.), closed M5 bar gating, market/spread/volume
  checks, safe `VISTA_MODE_SIGNAL_ONLY` / `InpEnableExecution = false` defaults.
  **MT5 Strategy Tester / runtime attach: NOT RUN.**

Not implemented / NOT RUN (planned in later milestones/phases):

- Python-to-MQL5 bridge (connecting Python Engines 01–08 / SQLite to the EA)
- MT5 Strategy Tester reports and Demo Forward Test (Milestones C–D)
- Backtest engine, walk-forward, Monte Carlo, and metrics (PHASE 4)
- Dashboard and continuous paper trading runner (PHASE 5)
- Live MT5 execution gate (PHASE 6 / Milestone E; requires `DEC-06` and owner sign-off)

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
├── README.md              Project front page (English)
├── README.th.md           Project front page (Thai / ภาษาไทย)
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
├── mt5/                   MT5 EA prototype source & compiled .ex5 (Strategy Tester NOT RUN)
│   └── Experts/           SARIDPOL_VISTA_R08.mq5 and SARIDPOL_VISTA_R08.ex5
├── src/saridpol_vista/    core/ (E01–E07, indicators), data/, config/, store/, strategy/, risk/, execution/, persistence/
├── tests/                 unit, architecture isolation, integration (vertical slice), and supply-chain tests
├── sbom/                  SBOM and dependency license inventory
├── benchmarks/            Benchmark harness (planned)
├── research/              Research notes and data procedures
├── scripts/               Setup, SBOM sanitize, and synthetic vertical-slice demo (`run_vertical_slice_demo.py`)
└── .github/workflows/     CI workflow (ci.yml, Python 3.11)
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
| Supply chain | CycloneDX (`cyclonedx-bom`), `pip-licenses` | Development tooling, not a runtime dependency |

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

PHASE 3 (R08 vertical slice) provides Engines 01-08 as Python libraries,
`scripts/run_vertical_slice_demo.py`, and the `vista` CLI (`--version`,
`--check-config`). See Section 10 for run instructions.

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

Engines are libraries in Python (with `scripts/run_vertical_slice_demo.py` demonstrating the synthetic E01–E08 pipeline):

```python
from saridpol_vista.core.engines import candle, value, structure, regime, location, entry, objective
from saridpol_vista.config import load_config
```

## 11. Test Instructions

The full plan is `docs/test-plan.md`. Implemented: tests T01-T11 (Engines 01-08,
`SymbolSpec` cost precedence, architecture isolation, `OrderIntent` persistence,
idempotency, `FakeBroker`, restart reconciliation, CLI, determinism, and supply-chain hygiene).

```bash
pytest -q
pytest -q --cov=saridpol_vista --cov-report=term-missing
python scripts/run_vertical_slice_demo.py
```

Local R08.1 verification on `2026-12-12` (Windows, Python 3.11.9, `.venv` on `d495613`):

```text
170 passed in 3.02s
all layers coverage: 86% (2863 statements, 396 missed)
```

R08 GitHub Actions CI run `48976974223` on `d495613ac2eb1ad6e8868565e5f65a8cdb10fe48`: **`success`** (`37s`).

T12-T15 (PHASE 4 backtest/validation) and **MT5 Strategy Tester / Demo Forward Test**
are **NOT RUN**. No test result in this project is estimated.

The same suite runs in CI (`.github/workflows/ci.yml`): install dependencies,
install the package, `pytest` with coverage, then `vista --version` and
`vista --check-config configs/default.yaml`. The CI run result is recorded in
`CHANGELOG.md`; a workflow file alone is not a passing build.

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

- PHASE 3 is in progress: Python Engines 01–08, SQLite `OrderIntent`
  persistence, and test-only `FakeBroker` pass synthetic tests, **but the
  Python-to-MQL5 bridge is not yet implemented**.
- `mt5/Experts/SARIDPOL_VISTA_R08.{mq5,ex5}` is a compiled non-executing
  prototype (`VISTA_MODE_SIGNAL_ONLY`, `InpEnableExecution = false`); **MT5
  Strategy Tester, chart attach, and Demo Forward Test have NOT RUN**.
- Formula weights and Engine 06/07 thresholds (`VAS`, regime, entry triggers)
  are provisional proposals (`PROPOSAL`). They need out-of-sample validation in PHASE 4.
- Resource targets (idle RAM <= 150 MB, normal <= 350 MB, peak <= 500 MB, CPU
  <= 30% of one vCPU) are design targets. No measurement exists.
- MT5 is Windows-only, so live execution is limited to Windows.
- BTCUSD only for the first research scope.
- Fresh-clone portability is verified on implementation and supply-chain
  changes and recorded in `docs/dev-environment.md` (not re-run on docs-only commits).
- Heikin-Ashi values are features, never fill prices. Engine 05 exposes no
  entry, fill or stop field (`tests/unit/test_engine_candle.py`).
- The Fibonacci and regime parameters are unvalidated proposals. No backtest
  exists, so no performance claim is made.
- No spread feed exists yet. Engines read `MarketContext.spread`; without it
  Engine 01 reports `spread_state = "missing"` and skips the spread test. It
  never treats missing spread as normal.
- The EMA 200 macro filter needs at least 200 closed bars. Below that the result
  says `macro_trend = "unknown"` and no filter is applied.
- Invalidation zones are display and risk information only. `entry_eligible` is
  the only field downstream entry logic may use.
- A parent impulse leg older than `location.max_leg_age_bars` (200) is rejected,
  so a very long trend run can temporarily have no Fibonacci anchors.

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
| `sbom/saridpol-vista.cdx.json` | CycloneDX SBOM of the tested environment |
| `sbom/dependency-licenses.json` | License inventory from `pip-licenses` |
| `.github/workflows/ci.yml` | CI: tests, coverage and CLI smoke tests |
| `docs/roadmap.md` | Phase roadmap and exit criteria |
| `docs/risk-register.md` | Risk register |
| `docs/phase-3-readiness-r05.md` | R05 PHASE 3 Readiness Assessment (**CONDITIONAL GO**) |
| `docs/handover-r05.md` | R05 Developer Handover Guide |
| `docs/phase-3-preimplementation-design-r06.md` | R06 PHASE 3 Pre-Implementation Design (**CONDITIONAL DESIGN READY**) |
| `docs/phase-3-data-contracts-r06.md` | R06 SymbolSpec, MTF Orchestrator, Engine 06–08 data contracts |
| `docs/phase-3-sqlite-design-r06.md` | R06 SQLite DDL, migrations, idempotency & crash recovery design |
| `docs/phase-3-test-matrix-r06.md` | R06 Traceable future test matrix (DESIGNED — NOT RUN) |
| `docs/phase-3-decision-register-r06.md` | R06 Owner Decision Register (`DEC-01`–`DEC-15`) |
| `docs/handover-r06.md` | R06 Developer Handover Addendum |
| `docs/phase-3-owner-decision-brief-r07.md` | R07 Owner Decision Brief (`DEC-01`–`DEC-06`, `OWNER DECISION REQUIRED`) |
| `docs/phase-3-readiness-gate-r07.md` | R07 Integrity Audit & PHASE 3 Implementation Gate |
| `docs/handover-r07.md` | R07 Developer & Owner Handover |
| `docs/delivery-acceleration-plan-r07-1.md` | R07.1 Delivery Acceleration Plan (Milestones A–E to MT5 EA) |
| `docs/handover-r07-1.md` | R07.1 Handover & Next Coding Increment |
| `docs/handover-r08.md` | R08 Handover (Python vertical slice + compiled MT5 EA prototype) |
| `docs/handover-r08-1.md` | R08.1 Documentation consistency & repository integrity audit |
| `docs/handover-r08-2.md` | R08.2 Final documentation & repository status closure |
| `docs/r09-strategy-tester-report.md` | R09 MT5 Strategy Tester validation report (`BTCUSDm`, `M5`, 30D/90D) |
| `docs/handover-r09.md` | R09 Handover, findings (`R09-F01`–`F03`), and E01–E08 bridge proposal |
| `mt5/README.md` | MT5 EA prototype build record, MetaEditor command & SHA-256 hashes |
| `README.th.md` | Thai translation of project front page (`ภาษาไทย`) |

## 17. Reference

- Repository: https://github.com/saridpol6-cpu/SARIDPOL-VISTA
- Repository owner: `saridpol6-cpu`
- Project timezone: Asia/Bangkok (UTC+07:00)

**Build a system that understands the market before it trades.**
