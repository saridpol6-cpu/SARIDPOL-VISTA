# Changelog

All notable changes to SARIDPOL VISTA are recorded in this file.

Format: [Keep a Changelog](https://keepachangelog.com/) style.
Timestamps are ISO 8601 in the project timezone `Asia/Bangkok` with offset
`+07:00`. Times are read from the development machine clock, never guessed.

---

## [0.2.0] - 2026-12-12T12:26:07+07:00

PHASE 2, part 1 — core data, strict configuration and the Indicator Core.
No engine is implemented yet.

### Added

- `src/saridpol_vista/errors.py` — `SaridpolError`, `ConfigError`,
  `DataIntegrityError` (error contract from `docs/engine-interfaces.md`).
- `src/saridpol_vista/timeutil.py` — `resolve_timezone` with a fixed +07:00
  fallback for Asia/Bangkok, so results do not depend on a tz database.
- `src/saridpol_vista/data/models.py` — frozen `Bar`, `Session` and
  `SymbolSpec`; `Bar` rejects bad OHLC, non-aware times and
  `available_time < close_time`.
- `src/saridpol_vista/data/validation.py` — `check_sequence` (duplicate, gap,
  ordering, mixed series) and closed-bar guard.
- `src/saridpol_vista/data/symbols.py` — symbol specification loader (YAML,
  unknown key is an error, no broker value in code).
- `src/saridpol_vista/store/bar_store.py` — `BarStore`: closed bars only,
  duplicate policy `error`/`drop`, gap guard, size limit, `window()`.
- `src/saridpol_vista/config/schema.py` — field tables from
  `docs/config-schema.md`; frozen section classes are built from them.
- `src/saridpol_vista/config/loader.py` — `load_config`, `parse_config`,
  `config_hash`: unknown keys, types, ranges, cross-field checks, relative
  paths only, live mode blocked, SHA-256 of the resolved configuration.
- `src/saridpol_vista/core/types.py` — `BarLike`/`SessionLike` protocols and
  `EPS`, so the core domain does not import the data layer.
- `src/saridpol_vista/core/indicators/` — `EMA`, `ATR` (Wilder), `SessionVWAP`
  (session/day/no reset, zero-volume bars skipped), `anchored_vwap`,
  `vwap_slope_atr`, `HeikinAshi` with both seeds, momentum and persistence.
- `tests/conftest.py`, `tests/unit/` — 41 tests: T01 data integrity, T02
  Heikin-Ashi, T03 VWAP/AVWAP, config loader, EMA/ATR.

### Changed

- Package version `0.1.0` -> `0.2.0`; `__phase__` now reports PHASE 2.
- `pyproject.toml`: pytest `pythonpath = ["src"]`, coverage settings.
- `README.md`: real status, implemented list, real test result, limitations.
- `docs/roadmap.md`: PHASE 2 marked IN PROGRESS, items 1-4 done.
- `docs/test-plan.md`: status table updated with the executed T01-T03.
- `tests/README.md`: describes the current suite instead of an empty folder.

### Fixed

- `BarStore.window()` used deque slicing, which raises `TypeError`; it now
  copies the deque before slicing. Found by `test_store_rejects_other_symbol_and_trims`.
- `.gitignore` used an unanchored `data/` rule, which also hid
  `src/saridpol_vista/data/`, so the data layer never reached the remote. The
  rule is now `/data/`. Found by the fresh-clone test
  (`ModuleNotFoundError: No module named 'saridpol_vista.data'`).

### Tests

Command: `.venv/Scripts/python -m pytest --cov=src/saridpol_vista/core
--cov=src/saridpol_vista/config --cov=src/saridpol_vista/data
--cov=src/saridpol_vista/store --cov-report=term-missing`

Result (2026-12-12T12:26:07+07:00, Windows, Python 3.11.9):

```
41 passed in 0.97s
core/ coverage: 94.7% (322/340 statements)
all layers coverage: 85%
```

- T04-T15: **NOT RUN** — Engine 01-08 do not exist yet.
- Determinism: the Heikin-Ashi history test and the config-hash test pass.
- Fresh clone of the official repository at commit `11f1cf5`, new virtual
  environment, `pip install -r requirements.txt`, `pytest -q`: **41 passed in
  0.82s**, `core/` coverage 95%. Recorded in `docs/dev-environment.md`.

### Notes

- The bar store is in memory only. SQLite persistence is PHASE 3.
- No benchmark has been run. Resource targets remain design targets.
- Live execution is still blocked in the loader, by test.

### Commit

- PHASE 2 part 1 feature commit: `b3993790c0e295500dc830b474009f2d7beb5eb0`
- `.gitignore` fix commit: `11f1cf53b802f0db0559149f4b6f645db736571f`
- Branch: `main`, pushed to `https://github.com/saridpol6-cpu/SARIDPOL-VISTA`

---

## [0.1.0] - 2026-12-12T12:00:19+07:00

PHASE 1 — Research & Specification. First commit of the repository.

### Added

- `README.md` — project overview, real status, install, test and benchmark
  instructions, cross-machine guide, known limitations, security notes.
- `ARCHITECTURE.md` — short architecture summary: layers, engine list, data
  contract.
- `docs/SARIDPOL_VISTA_SPEC_V1.md` — master specification: mission, scope,
  design principles, 8 engines, multi-timeframe model, setup decision model,
  market scope, backtest and risk requirements, acceptance criteria.
- `docs/architecture/components.md` — system component diagram (Mermaid) and
  component responsibility table.
- `docs/architecture/data-flow.md` — data flow diagram (Mermaid) for research,
  backtest and live paths, plus bar-close event sequence.
- `docs/engine-interfaces.md` — input/output contract for every engine, shared
  data models, error contract, mode separation.
- `docs/state-machines.md` — setup lifecycle, structure lifecycle, position
  lifecycle, risk gate decision state machine, transition tables.
- `docs/formula-specification.md` — Heikin-Ashi, VWAP, AVWAP, ATR, EMA, VAS,
  swing detection, Fibonacci zones, risk and reward formulas, with parameter
  names, seeds, edge cases and look-ahead rules.
- `docs/config-schema.md` — configuration schema, field types, defaults and
  validation rules.
- `docs/test-plan.md` — 15 test categories mapped to unit, integration,
  regression and end-to-end levels, with required cases and evidence rules.
- `docs/benchmark-plan.md` — LOW / STANDARD / HIGH profiles, resource metrics,
  measurement protocol, reporting template.
- `docs/license-report.md` — originality statement, dependency license audit,
  data source audit, SBOM procedure, open actions.
- `docs/roadmap.md` — PHASE 1 to PHASE 6 with deliverables and exit criteria.
- `docs/risk-register.md` — risk register with owners, severity and mitigation.
- `docs/dev-environment.md` — portable setup guide and fresh-clone test record.
- `configs/default.yaml` — reference configuration instance that follows the
  schema.
- `configs/symbols/BTCUSD.yaml` — symbol specification template with alias
  support and no hardcoded broker values.
- `LICENSE` — proprietary license, all rights reserved.
- `NOTICE` — originality and third-party notice.
- `CONTRIBUTING.md`, `SECURITY.md` — contribution and security policy.
- `pyproject.toml`, `requirements.txt` — project metadata and dependencies.
- `.env.example`, `.gitignore` — environment variable names and ignore rules.
- `research/README.md` — data preparation procedure and data commit policy.
- Directory skeleton: `src/saridpol_vista/`, `tests/`, `benchmarks/`,
  `scripts/`, `.github/workflows/`.

### Changed

- Initial repository state. No previous version exists.

### Fixed

- Nothing. No code exists yet.

### Tests

- `pytest -q` — **NOT RUN**: PHASE 1 contains no test code. Test plan is
  documented only (`docs/test-plan.md`). No test result is claimed.

### Notes

- This build contains documents and configuration only. No engine, no broker
  adapter and no dashboard are implemented.
- Formula weights and thresholds are proposals. They require out-of-sample
  validation in PHASE 4 before any performance claim.
- Resource targets are design targets. No benchmark has been executed.
- Live and real-money execution is not implemented.
- Fresh-clone portability is not yet verified. It is verified in PHASE 2.

### Commit

- PHASE 1 content commit: `7c61444f65708eb2e6074e5ad51a3a23840ff3d0`
- Branch: `main`, based on `fa204a6 Initial commit`
- GitHub push: recorded in the report of this build (see `docs/dev-environment.md`
  for the local install record).
