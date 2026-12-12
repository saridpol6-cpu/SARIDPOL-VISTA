# IP and Dependency License Report

Version 1.0 — 2026-12-12T12:00:19+07:00 — PHASE 1 audit.

## 1. Originality statement

SARIDPOL VISTA is independent original development. It is not a fork, port or
copy of any existing product, indicator package or repository. No source code
from another project was copied.

The project uses published general ideas: Heikin-Ashi candles, VWAP, anchored
VWAP, ATR, EMA, Fibonacci ratios, market structure, liquidity sweeps, and
standard risk management. These are public concepts. Their implementation,
scoring, thresholds, state machines and rules here are specific to this project.

The name `SARIDPOL VISTA` and its subsystem names (`Market Regime Engine`,
`Market Value Engine`, `Value Acceptance Score`, and so on) are used only for
this project. They do not refer to another product.

## 2. Ongoing obligations

| # | Obligation | Status |
|---|---|---|
| 1 | New architecture, code, data structures, UI, docs | Done at spec level |
| 2 | No source copying from other repositories or indicators | Policy in place |
| 3 | Own implementation of public concepts | Ongoing rule |
| 4 | No misleading product naming | Policy in place |
| 5 | SBOM and dependency license inventory | Partial, see section 3 |
| 6 | Record source of libraries, algorithms, datasets | This document |
| 7 | LICENSE / NOTICE / copyright | Done |
| 8 | Development history in Git | In place |
| 9 | License check of direct and indirect dependencies | Plans in place |

## 3. Dependency license audit

Direct dependencies (planned, not installed for PHASE 1):

| Package | Version range | License | Category | Risk |
|---|---|---|---|---|
| NumPy | >=1.26,<3 | BSD-3-Clause | permissive | low |
| Pandas | >=2.1,<3 | BSD-3-Clause | permissive | low |
| PyYAML | >=6.0,<7 | MIT | permissive | low |
| pytest | >=8.0,<9 | MIT | dev only | low |
| pytest-cov | >=5.0,<7 | MIT | dev only | low |
| psutil | >=5.9,<7 | BSD-3-Clause | dev only | low |
| FastAPI | >=0.110,<1 | MIT | optional, PHASE 5 | low |
| Uvicorn | >=0.29,<1 | BSD-3-Clause | optional, PHASE 5 | low |
| MetaTrader5 | >=5.0.45 | proprietary vendor EULA | optional, PHASE 6 | medium |

Notes:
- Pandas depends on NumPy, pytz and python-dateutil (all permissive).
- NumPy optionally pulls in BLAS/LAPACK (BSD-style licenses).
- No copyleft (GPL/AGPL/LGPL) dependency is planned. A new copyleft dependency
  needs written owner approval.
- `MetaTrader5` is vendor software. It is not redistributed here. The user
  installs it and accepts the vendor terms. Broker terms of service for
  algorithmic trading must be checked before PHASE 6.

Transitive audit status: **not yet collected.** Procedure for PHASE 2:

```bash
python -m pip install -r requirements.txt
python -m pip install pip-licenses
pip-licenses --format=json --with-urls --with-license-file \
  > sbom/dependency-licenses.json
```

That file becomes the SBOM dependency inventory. It is regenerated when
`requirements.txt` changes.

## 4. Data source audit

| Data | Owner | License rules | Committed |
|---|---|---|---|
| Historical OHLC BTCUSD | user's own provider | provider terms | No |
| Tick data | user's own provider | provider terms | No |
| Broker symbol specs | broker | derived facts, not redistributed as a dataset | Template only |
| Synthetic fixtures | this project | project license | Yes (code only) |

Market data is never committed. `research/README.md` describes how to obtain
and place it locally.

## 5. Code provenance

| Component | Origin | Note |
|---|---|---|
| All docs in PHASE 1 | written for this project | — |
| Future Core Domain | written for this project | — |
| Public formula references | textbooks and public documentation | own implementation |

Third-party code snippets, if any are ever used, require a `NOTICE` entry with
the source URL and the license text. None are used today.

## 6. Contributor rights

The project owner holds the code. Contributor work needs a written agreement
(CLA or work-for-hire) before it is merged. Adding a name to source code does
not transfer rights.

## 7. Open actions

| # | Action | Owner | Phase |
|---|---|---|---|
| 1 | Generate `sbom/dependency-licenses.json` | dev | 2 |
| 2 | Confirm broker terms for algorithmic trading | owner | 5 |
| 3 | Confirm data provider terms for backtest use | owner | 2 |
| 4 | Review MetaTrader5 EULA obligations | owner | 6 |
| 5 | Decide the final LICENSE (proprietary vs open) | owner | before any public use |

## 8. Conclusion

No license conflict is known at PHASE 1. All planned direct dependencies are
permissive. The two open risks are the proprietary broker package (PHASE 6) and
the data provider terms.
