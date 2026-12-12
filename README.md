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
| Version | `0.1.0` (specification build) |
| Development phase | **PHASE 1 — Research & Specification (COMPLETE)** |
| Next phase | PHASE 2 — Core Intelligence (not started) |
| Branch | `main` |
| Executable code | **None yet** |
| Live trading | **Not implemented. Not planned before PHASE 6.** |
| Last updated | 2026-12-12T12:00:19+07:00 (Asia/Bangkok) |

> This is a specification-only build. No engine, no broker adapter and no
> dashboard exist yet. This README does not describe any behaviour that is not
> implemented.

## 3. Implemented Features

Implemented and delivered in PHASE 1 (documents only):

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

- Heikin-Ashi calculator, VWAP / AVWAP
- Market Regime, Market Value, Structure, Location engines
- Entry, Objective, Trade Management engines
- Portfolio Risk Supervisor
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
├── src/saridpol_vista/    Source code (empty in PHASE 1)
├── tests/                 Automated tests (empty in PHASE 1)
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

Not available. There is no entry point in PHASE 1. Planned entry point:

```bash
python -m saridpol_vista --help        # PHASE 2+
```

## 11. Test Instructions

The test suite is defined in `docs/test-plan.md`. It has no implementation yet.

```bash
pytest -q                 # currently collects 0 tests
```

PHASE 1 test result: **NOT RUN — no test code exists in this phase.** Every
future report must state real results only.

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
8. Run the tests: `pytest -q`.
9. Start work from the latest commit. Pull before you start, push after you
   finish.

Read `docs/dev-environment.md` for details and for the fresh-clone test record.

## 14. Known Limitations

- PHASE 1 delivers documents only. Nothing executes.
- Formula weights (VAS, regime thresholds) are proposals. They need
  out-of-sample validation in PHASE 4.
- Resource targets (idle RAM <= 150 MB, normal <= 350 MB, peak <= 500 MB, CPU
  <= 30% of one vCPU) are design targets. No measurement exists.
- MT5 is Windows-only, so live execution is limited to Windows.
- BTCUSD only for the first research scope.
- Fresh-clone portability is **not yet verified**. Record it after the first
  install test in PHASE 2.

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
