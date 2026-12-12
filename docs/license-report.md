# IP and Dependency License Report

Version 1.2 — 2026-12-12 (updated in Cleanup R02: sanitized SBOM and license
inventory to remove machine-specific local paths). Version 1.1
(2026-12-12T13:59:56+07:00) was PHASE 2 cleanup R01. Version 1.0
(2026-12-12T12:00:19+07:00) was the PHASE 1 planning audit.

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

Direct dependencies, installed versions and license identifiers. The version
ranges stay in `requirements.txt` and `pyproject.toml`; the versions below are
the ones actually installed when the SBOM was generated. The license column is
the identifier that `pip-licenses` read from each package's own metadata, so a
package that declares a compound expression shows as it declares it.

| Package | Installed | License (metadata) | Category | Risk |
|---|---|---|---|---|
| NumPy | 2.4.6 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | runtime | low |
| Pandas | 2.3.3 | BSD-3-Clause (reported as `BSD License`) | runtime | low |
| PyYAML | 6.0.4 | MIT | runtime | low |
| pytest | 8.4.2 | MIT | dev only | low |
| pytest-cov | 6.3.0 | MIT | dev only | low |
| coverage | 7.18.0 | Apache-2.0 | dev only, via pytest-cov | low |
| psutil | 6.1.1 | BSD-3-Clause (reported as `BSD License`) | dev only | low |
| python-dateutil | 4.0.0 | BSD-3-Clause | runtime, via Pandas | low |
| pytz | 2026.6 | MIT | runtime, via Pandas | low |
| tzdata | 2026.6 | Apache-2.0 | runtime, via Pandas on Windows | low |
| six | 1.17.0 | MIT | runtime, via python-dateutil | low |
| cyclonedx-bom | 9.0.2 | Apache-2.0 | audit tool | low |
| pip-licenses | 5.5.5 | MIT | audit tool | low |

FastAPI, Uvicorn and MetaTrader5 are still optional and not installed, so they
are not part of the SBOM.

Notes:
- Pandas depends on NumPy, pytz, python-dateutil and tzdata (all permissive).
- NumPy may pull in BLAS/LAPACK (BSD-style licenses).
- No copyleft dependency is present in the runtime set. The audit and test
toolchain contains one weak-copyleft package, `fqdn` 1.6.0 (MPL-2.0), which is
pulled in by `jsonschema[format-nongpl]`, which `cyclonedx-python-lib` requests. It is used only while
the SBOM is generated, is not imported by SARIDPOL VISTA and is not
redistributed. MPL-2.0 is file-level copyleft and does not affect this
project's proprietary license.
- `MetaTrader5` is vendor software. It is not redistributed here. The user
installs it and accepts the vendor terms. Broker terms of service for
algorithmic trading must be checked before PHASE 6.

## 3.1 SBOM (generated 2026-12-12T13:58+07:00)

| Item | Value |
|---|---|
| Format | CycloneDX 1.6, JSON |
| File | `sbom/saridpol-vista.cdx.json` |
| Tool | `cyclonedx-bom` 9.0.2 (`cyclonedx-py environment`) |
| Root component | `saridpol-vista` 0.3.1 |
| Components | 50 installed distributions plus the root component (51 entries) |
| License inventory | `sbom/dependency-licenses.json`, `pip-licenses` 5.5.5 |

Generation commands, run in an activated virtual environment with the project
installed (`pip install -e .`):

```bash
pip install cyclonedx-bom pip-licenses
cyclonedx-py environment --pyproject pyproject.toml \
  --spec-version 1.6 --output-format JSON \
  --output-file sbom/saridpol-vista.cdx.json
pip-licenses --format=json --with-urls --with-license-file --with-notice-file \
  > sbom/dependency-licenses.json
python scripts/sanitize_sbom.py
python scripts/sanitize_sbom.py --check
```

`scripts/sanitize_sbom.py` removes machine-specific local filesystem paths
(`LicenseFile` and `NoticeFile` in `dependency-licenses.json`, and `file:///`
source URLs in `saridpol-vista.cdx.json`) while preserving package names,
installed versions, license identifiers, project URLs, and substantive license
and notice text. It also clears binary `.pyc` content that `pip-licenses`
mistakenly picked up as a license file for `cyclonedx-python-lib`
(`__pycache__/license.cpython-311.pyc`). `tests/unit/test_supply_chain.py`
verifies in pytest/CI that no local absolute paths return.

Regenerate and sanitize both files when `requirements.txt` or `pyproject.toml`
changes, and record the new date here.

Limitations of this SBOM:
- It describes the tested development environment, so it includes the test,
packaging and audit tools. Those are not runtime dependencies.
- The root component has no license field, because the project license is
proprietary and is not an SPDX identifier. `LICENSE` and `NOTICE` are the
source of truth for it.
- License text files are included in `dependency-licenses.json` when a package
ships one (except `cyclonedx-python-lib`, where `pip-licenses` matched a
compiled `.pyc` module instead of a license file; that binary blob is cleared
by `scripts/sanitize_sbom.py`). Packages that declare no license appear with
the identifier their metadata shows; none were guessed.
- A permissive license identifier does not by itself constitute legal clearance;
ambiguous or compound metadata should be reviewed before any distribution.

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
| 1 | Generate `sbom/dependency-licenses.json` | dev | Done 2026-12-12 |
| 2 | Confirm broker terms for algorithmic trading | owner | 5 |
| 3 | Confirm data provider terms for backtest use | owner | 2 |
| 4 | Review MetaTrader5 EULA obligations | owner | 6 |
| 5 | Decide the final LICENSE (proprietary vs open) | owner | before any public use |
| 6 | Regenerate the SBOM when dependencies change | dev | every dependency change |

## 8. Conclusion

No license conflict is known at PHASE 1. All planned direct dependencies are
permissive. The two open risks are the proprietary broker package (PHASE 6) and
the data provider terms.
