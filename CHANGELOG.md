# Changelog

All notable changes to SARIDPOL VISTA are recorded in this file.

Format: [Keep a Changelog](https://keepachangelog.com/) style.
Timestamps are ISO 8601 in the project timezone `Asia/Bangkok` with offset
`+07:00`. Times are read from the development machine clock, never guessed.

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
