# SARIDPOL VISTA — PHASE 3 Readiness Assessment (R05)

**Revision:** R05  
**Date:** 2026-12-12T18:08:48+07:00 (`Asia/Bangkok`)  
**Repository:** https://github.com/saridpol6-cpu/SARIDPOL-VISTA  
**Default Branch:** `main`  
**Audited HEAD (before R05 commit):** `76a9fcdaf3ace6d569ea0482f276173872e84b5e`  
**Package Version:** `0.3.1` (`PHASE 2 - core intelligence (audit remediation)`)  
**Audit Mode:** Read-only code, architecture, test, CI, and supply-chain verification  
**Recommendation:** **CONDITIONAL GO**

---

## 1. Executive Summary

SARIDPOL VISTA has completed **PHASE 1 (Specification)** and **PHASE 2 (Core Intelligence + Audit Remediation F-01 to F-06 + EMA 200)** and has undergone cleanup and evidence audits R01–R04. At the audited `origin/main` HEAD (`76a9fcdaf3ace6d569ea0482f276173872e84b5e`), the repository is clean, deterministic, portable, and free of live trading or broker execution code:

- **Engines 01–05**, `Indicator Core`, `BarStore`, `data` models/validation, strict `config` loader, and the `vista` CLI are implemented and tested (`150 passed`, `95%` coverage on `core/`, `91%` across all implemented layers).
- **GitHub Actions CI** on current HEAD `76a9fcdaf3ace6d569ea0482f276173872e84b5e` (run `48958345400`) completed with conclusion **`success`** across all 11 job steps.
- **Supply chain** (`sbom/saridpol-vista.cdx.json` and `sbom/dependency-licenses.json`) is sanitized of local paths, guarded by `scripts/sanitize_sbom.py --check` and `tests/unit/test_supply_chain.py`, and free of secrets.
- **Trading safety boundaries** hold: Core Domain does not import MT5 or data/config/execution layers, and both `mode: live` and `execution.allow_live: true` raise `ConfigError`.

However, code-level and specification inspection identified concrete **PHASE 3 readiness gaps** that prevent an unconditional GO:

1. `data/symbols.py` validates `digits`, `spread`, `commission`, and `swap` from `configs/symbols/BTCUSD.yaml` and then **discards them** rather than storing them on `SymbolSpec`—yet Engine 07 cost/rounding and Engine 08 spread checks require them.
2. No **SQLite persistence schema** (tables, migrations, idempotency constraints, or restart-recovery queries) is specified in `docs/`, despite `roadmap.md` and `test-plan.md` (T11) requiring SQLite persistence and audit logging in PHASE 3.
3. **Engine 06/07/08 contracts** in `docs/engine-interfaces.md` and `docs/formula-specification.md` leave key ambiguities (multi-timeframe orchestration mapping across 6 timeframes, exact parameter bindings for `failed_continuation`/`box_break_retest`/`session_open`, Engine 07 target selection and partial-close/trailing state math, and the boundary between PHASE 3 fake/paper execution for T09–T11 vs PHASE 5 paper trading).
4. Supporting non-engine gaps exist: `tests/unit/test_architecture.py` (promised in `docs/architecture/components.md`) is absent, no runtime logging module consumes the validated `logging` config section, and `ARCHITECTURE.md` §6 still reads `PHASE 1 documents only`.

**Verdict: CONDITIONAL GO** — PHASE 3 may begin once the pre-PHASE-3 contract clarifications and owner decisions in Sections 9–11 are closed.

---

## 2. Audit Scope and Method

- **Mode:** Strictly read-only audit of code, tests, specs, configs, SBOM, and GitHub metadata. Zero files under `src/`, `tests/`, `scripts/`, `configs/`, `sbom/`, or `.github/` were modified.
- **Evidence Sources Inspected:**
  - Live GitHub state via `gh auth status`, `gh repo view`, `gh pr list`, `gh run list`, `gh run view`, `gh api`, and `git fetch`/`git log`.
  - Complete source inspection of `src/saridpol_vista/` (`__init__.py`, `__main__.py`, `errors.py`, `timeutil.py`, `config/`, `data/`, `store/`, `core/models.py`, `core/engines/*`).
  - Specification & governance docs (`README.md`, `CHANGELOG.md`, `ARCHITECTURE.md`, `SECURITY.md`, `docs/SARIDPOL_VISTA_SPEC_V1.md`, `docs/roadmap.md`, `docs/engine-interfaces.md`, `docs/state-machines.md`, `docs/formula-specification.md`, `docs/test-plan.md`, `docs/benchmark-plan.md`, `docs/risk-register.md`, `docs/license-report.md`, `docs/dev-environment.md`, `configs/default.yaml`, `configs/symbols/BTCUSD.yaml`).
  - Local read-only executions on HEAD `76a9fcd`: `pytest` with coverage, `vista --version`, `vista --check-config`, `scripts/sanitize_sbom.py --check`, and secret scan.

---

## 3. Verified Repository State

Checked on `2026-12-12T18:08+07:00`:

| Property | Verified Value |
|---|---|
| Repository | `saridpol6-cpu/SARIDPOL-VISTA` (`PUBLIC`, not archived, not a fork) |
| Authenticated Account | `saridpol6-cpu` (`ADMIN` permission; scopes: `gist`, `read:org`, `repo`, `workflow`) |
| Default Branch | `main` (only branch present; 0 tags; 0 pull requests) |
| Remote `origin/main` HEAD (before R05) | `76a9fcdaf3ace6d569ea0482f276173872e84b5e` (`2026-12-12 16:33:40 +0700`, `docs: finalize R04 repository evidence audit`) |
| Changes After R04 | None prior to R05 |
| Latest Engine / Source Code Commit | `96829e30b5737f7173bef436fdde34473dca0f57` (`src/` unchanged since `96829e30`) |
| Latest Supply-Chain / Cleanup Code Commit | `c47cd1def69a5469a4534426d72fb8ca81b9531e` (`scripts/sanitize_sbom.py`, `test_supply_chain.py`) |
| Latest Clean-Clone Tested Commit | `c47cd1def69a5469a4534426d72fb8ca81b9531e` (not re-run on docs-only R03/R04 commits) |
| Branch Protection on `main` | Not configured (`HTTP 404: Branch not protected`) |
| Working Tree Status (before R05 edits) | Clean (`## main`) |

---

## 4. PHASE 2 Engine Inventory (Verified from Source Code)

| Engine | Module & Version | Inputs | Key Outputs | Dependencies & Data Flow | Tests & Coverage |
|---|---|---|---|---|---|
| **E01** Market Regime | `src/saridpol_vista/core/engines/regime.py` (`1.1.0`) | `MarketContext` (`select_view`: `context`, `setup`, `entry`, `structure`, `macro`), `RegimeConfig`, `IndicatorsConfig` | `RegimeResult`: `regime`, `trend_direction`, `trend_strength`, `volatility_state`, `confidence`, `evidence` (4 families), `macro_trend`, `macro_ema`, `spread_state`, `spread_ratio`, `spread_median` | Uses `ema_series`, `atr_series`, `vwap_series`, `vwap_slope_atr`, `ha_series`, `ha_persistence`, and `structure.{detect_swings, label_swings, structure_direction}`. Requires `min_evidence_families` agreement; checks ATR & spread anomaly independently. | Unit + audit tests; **93%** line coverage (174 stmts, 12 missed) |
| **E02** Market Value | `src/saridpol_vista/core/engines/value.py` (`1.0.0`) | `MarketContext` (`select_view`: `entry`, `setup`, `context`), `ValueConfig`, `IndicatorsConfig` | `ValueResult`: `vas` (`[-1, 1]`), `acceptance` (`[0, 1]`), `directional_bias`, `state`, `reference_vwap`, `anchored_vwap`, `vwap_slope_atr`, `distance_atr`, `value_zones`, `migration`, `component_scores`, `weights_applied` | Uses `vwap_series`, `atr_series`, `vwap_slope_atr`, `anchored_vwap`. Normalizes & validates 5 component weights via `normalized_weights()`. | Unit + audit scenario tests; **96%** line coverage (125 stmts, 5 missed) |
| **E03** Structural Intelligence | `src/saridpol_vista/core/engines/structure.py` (`1.1.0`) | `MarketContext` (`select_view`: `setup`, `entry`, `context`, `structure`), `StructureConfig`, `IndicatorsConfig` | `StructureResult`: `state` (`UNCONFIRMED`, `VALUE_TRANSITION`, `CLOSE_CONFIRMED`, `STRUCTURE_CONFIRMED`, `INVALIDATED`), `direction`, `swings`, `events` (`BOS`, `CHOCH`, `SWEEP`, `WICK_BREAK`, `FAILED_BREAK`, `INVALIDATION`), `active_structures`, `parent_structure_id`, `parent_leg` (`ImpulseLeg`), `invalidation_rule` | Uses `atr_series`. Swings appear only at `bar_index + strength`. Noise filter compares against last surviving swing. `parent_leg` built from newest swing and nearest opposite swing before it. | Unit + audit + regression tests; **96%** line coverage (228 stmts, 10 missed) |
| **E04** Location Intelligence | `src/saridpol_vista/core/engines/location.py` (`1.1.0`) | `MarketContext` (`select_view`: `setup`, `entry`, `context`, `structure`), `StructureResult`, `LocationConfig`, `IndicatorsConfig` | `LocationResult`: `zones` (`entry_zones`, `target_zones`, `invalidation_zones`), `price_in_zone`, `price_in_entry_zone`, `price_in_invalidation_zone`, `entry_eligible`, `nearest_zone_id`, `source_structure_id`, `invalidation_rule` | Uses `atr_series`, `mean_of`. Anchors exclusively on `structure.parent_leg` after validating swing IDs, direction, price order, confirmation time, non-future bars, and `max_leg_age_bars`. Whitelists `retracement`/`pullback` as entry candidates. | Unit + audit tests; **94%** line coverage (148 stmts, 9 missed) |
| **E05** Candle & Momentum | `src/saridpol_vista/core/engines/candle.py` (`1.0.0`) | `MarketContext` (`select_view`: `entry`, `setup`, `context`), `CandleConfig`, `IndicatorsConfig` | `CandleResult`: `ha_bars`, `direction`, `body_ratio`, `upper_wick_ratio`, `lower_wick_ratio`, `consecutive_count`, `body_change`, `momentum`, `persistence` | Uses `ha_series`, `atr_series`, `ha_momentum`, `ha_persistence`. Exposes no entry/fill/stop fields (INV-08). | Unit tests; **96%** line coverage (48 stmts, 2 missed) |

Supporting implemented modules verified in `src/saridpol_vista/`:
- `core/models.py` (95%), `core/types.py` (96%), `core/indicators/{atr,ema,heikin_ashi,series,sessions,vwap}.py` (87%–100%).
- `config/schema.py` (100%), `config/loader.py` (77% — strict schema, unknown-key rejection, range/cross-field checks, SHA-256 `config_hash`, live mode blocked).
- `data/models.py` (82%), `data/symbols.py` (73%), `data/validation.py` (74%), `store/bar_store.py` (86% — closed bars only, gap guard, duplicate policy, bounded deque).
- `errors.py` (`SaridpolError`, `ConfigError`, `DataIntegrityError`), `timeutil.py` (`resolve_timezone` with fixed `+07:00` / `UTC` fallback), `__main__.py` (`vista --version`, `vista --check-config`).

---

## 5. Architecture and Data Flow Findings

1. **Core Domain Isolation (Verified):** Core modules import only standard library modules and sibling `core` modules, reading bars via `BarLike`/`SessionLike` protocols in `core/types.py`. No `MetaTrader5`, network, file-I/O, or `datetime.now()` calls appear inside `core/`.
2. **Closed-Bar & Anti-Look-Ahead Discipline (Verified):** `usable_bars()` filters `bar.close_time <= decision_time and bar.available_time <= decision_time`; `Bar.__post_init__` enforces `available_time >= close_time > open_time`; Engine 03 delays swing visibility until `bar_index + strength`.
3. **Finding F-R05-01 (Data Contract / `SymbolSpec` Loss):** `configs/symbols/BTCUSD.yaml` defines `digits: 2`, `spread`, `commission`, and `swap`. `parse_symbol_spec` in `src/saridpol_vista/data/symbols.py` permits these keys in `allowed`, **but does not parse or store them in `SymbolSpec`**. PHASE 3 Engine 07 (`costs = spread_cost + slippage_estimate + commission`) and Engine 08 (`max_spread_atr`) will need access to instrument cost/precision metadata.
4. **Finding F-R05-02 (Timeframe Selection Coupling):** Each engine calls `select_view(ctx, (...))` with hardcoded preference tuples (`E01` prefers `context`; `E02`/`E05` prefer `entry`; `E03`/`E04` prefer `setup`). In single-timeframe tests this works automatically, but in PHASE 3 multi-timeframe orchestration (`D1, H4, H1, M15, M5, M1`), `SetupOrchestrator` must explicitly handle `D1`/`H4` macro/structure contexts vs `M15`/`M5`/`M1` entry/execution triggers and enforce the `SPEC_V1` §6 rule that higher-TF bars are closed before lower-TF evaluation.
5. **Finding F-R05-03 (Unenforced Architecture Boundary Test):** `docs/architecture/components.md` §3 states `tests/unit/test_architecture.py (PHASE 2) will check imports mechanically`, but this test file does not exist.
6. **Finding F-R05-04 (Unimplemented Cross-Cutting Infrastructure):**
   - `logging` config is validated (`schema.py`), but no logger setup module exists in `src/saridpol_vista/`.
   - `errors.py` defines `ConfigError` and `DataIntegrityError`, but not `BrokerTimeout`, `BrokerRejection`, or `RiskBlocked` from `docs/engine-interfaces.md` §10.
   - `data/` has no CSV or SQLite bar feed loader yet (planned in `research/README.md` and `roadmap.md` PHASE 4).
   - `ARCHITECTURE.md` §6 is stale (`PHASE 1 documents only. No layer is implemented yet.`).
7. **Finding F-R05-05 (Unused Runtime Deps in Codebase):** `requirements.txt` and `pyproject.toml` require `numpy>=1.26,<3` and `pandas>=2.1,<3`, though `src/saridpol_vista/` currently imports neither (pure Python stdlib + `PyYAML`).

---

## 6. Test and CI Evidence

### 6.1 Local Read-Only Execution on Current HEAD (`76a9fcdaf3ace6d569ea0482f276173872e84b5e`)

Executed on `2026-12-12T18:08+07:00` (Windows, Python `3.11.9`):

| Check | Exact Command | Result |
|---|---|---|
| Full suite + all-layer coverage | `.venv\Scripts\python.exe -m pytest --cov=src/saridpol_vista/core --cov=src/saridpol_vista/config --cov=src/saridpol_vista/data --cov=src/saridpol_vista/store --cov-report=term-missing` | **150 passed in 2.03s**, 0 failed, 0 skipped; **91%** (`1853` stmts, `170` missed), exit `0` |
| Core-only coverage | `.venv\Scripts\python.exe -m pytest --cov=src/saridpol_vista/core --cov-report=term` | **150 passed in 1.92s**; **95%** (`1304` stmts, `63` missed), exit `0` |
| CLI version | `.venv\Scripts\vista.exe --version` | `SARIDPOL VISTA 0.3.1 (PHASE 2 - core intelligence (audit remediation))`, exit `0` |
| CLI config validation | `.venv\Scripts\vista.exe --check-config configs/default.yaml` | `config OK: configs/default.yaml`, `mode: backtest`, `symbol: BTCUSD`, hash `5a14f15a75d0e32b72f987a658b4170bb82ed5801f7eacaad54c3b19cdda7b82`, exit `0` |
| Supply-chain sanitizer | `.venv\Scripts\python.exe scripts\sanitize_sbom.py --check` | `OK` on both `sbom/dependency-licenses.json` and `sbom/saridpol-vista.cdx.json`, exit `0` |

### 6.2 GitHub Actions CI Evidence (Verified from GitHub)

Workflow: `.github/workflows/ci.yml` (`test (Python 3.11)` on `ubuntu-latest`).

| Commit SHA | Scope | Run ID | Conclusion | Steps |
|---|---|---|---|---|
| `76a9fcdaf3ace6d569ea0482f276173872e84b5e` | R04 docs (current HEAD) | [`48958345400`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48958345400) | `completed` / **`success`** | 11/11 success |
| `de06b442f71d4c46bc708a6378605d646c871cf5` | R03 docs | [`48957544765`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48957544765) | `completed` / **`success`** | 11/11 success |
| `22aad8938c619bbb780ee2b768b131ba4cb8b05b` | R02 docs | [`48956967949`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48956967949) | `completed` / **`success`** | 11/11 success |
| `c47cd1def69a5469a4534426d72fb8ca81b9531e` | R02 F-07 implementation | [`48956842212`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48956842212) | `completed` / **`success`** | 11/11 success |

### 6.3 Clean-Clone & Unexecuted Test Categories

- **Clean-Clone Evidence:** Most recent clean-clone test ran at `c47cd1def69a5469a4534426d72fb8ca81b9531e` (`2026-12-12T16:17+07:00`, Windows, Python `3.11.9`, Git `2.56.1.windows.1`) -> **PASS** (150 tests, 91% coverage, CLI exit `0`, sanitizer exit `0`). Clean clone was **not** re-run on docs-only commits `22aad89`, `de06b442`, `76a9fcd`, or R05.
- **Not Implemented / NOT RUN:** Test categories **T07–T15** (`test-plan.md`), `benchmarks/` workloads **W1–W6** (`benchmark-plan.md`), and static HA fill-price enforcement test (noted in `test-plan.md` T02).

---

## 7. Supply Chain and Security Findings

- **SBOM & License Inventory:** `sbom/saridpol-vista.cdx.json` (CycloneDX 1.6 JSON, 51 components incl. root) and `sbom/dependency-licenses.json` (47 distributions from `pip-licenses`) pass `scripts/sanitize_sbom.py --check` and `tests/unit/test_supply_chain.py`. Note: both files describe the dev/audit toolchain (`cyclonedx-bom`, `pip-licenses`, `pytest`, `coverage`, `fqdn` MPL-2.0) in addition to runtime dependencies (`NumPy`, `Pandas`, `PyYAML`). License identifiers come from package metadata and are not by themselves legal clearance.
- **Dependency Consistency:** `requirements.txt` and `pyproject.toml` align on runtime and dev ranges (`numpy`, `pandas`, `PyYAML`, `pytest`, `pytest-cov`, `psutil`). No lockfile (`requirements.lock`) exists; CI relies on range specs.
- **Packaging Warning:** `setuptools` emits a `BuildBackendWarning` on `pip install -e .` because `pyproject.toml` uses a TOML table for `project.license` (deprecated by `2027-Feb-18`).
- **Secret Hygiene:** Repo-wide scan (excluding `.git`, `.venv`, caches, `.env`) found **0** token/key matches (`gho_`, `ghp_`, `sk-`, private keys). `.env` is ignored by `.gitignore`.
- **Trading Safety:** No MT5 import, no broker socket/API, no order execution code exists. `config/loader.py` blocks `mode="live"` and `execution.allow_live=True` with `ConfigError`. `RISK_EMERGENCY_STOP` and risk limits exist in config schema (`configs/default.yaml`) awaiting Engine 08 implementation.

---

## 8. PHASE 3 Readiness Matrix

| Category | Status | Evidence & Rationale |
|---|---|---|
| **Repository Integrity** | **READY** | Clean `main` at `76a9fcdaf3ace6d569ea0482f276173872e84b5e`; full traceable history; README/CHANGELOG/dev-env aligned in R04; branch protection off by owner preference (`HTTP 404`). |
| **Development Environment** | **READY** | Clean-clone reproducible at `c47cd1d`; `requirements.txt`, `pyproject.toml`, `.env.example`, and `vista` CLI verified on Python `3.11.9`. |
| **PHASE 2 Engines (01–05)** | **READY** | Engines 01–05 implemented cleanly as pure deterministic functions; 93–96% unit coverage per engine (`core/` 95% total); F-01..F-06 & EMA200 remediated and regression-tested. |
| **Data Contracts** | **CONDITIONALLY READY** | Closed-bar/`available_time` guards and PHASE 2 models are solid; **gaps:** `SymbolSpec` drops `digits`/`spread`/`commission`/`swap` from YAML; PHASE 3 dataclasses (`EntryCandidate`, `TradePlan`, `PositionState`, `OrderIntent`, `PortfolioState`, `RiskDecision`, `SetupEvent`) are not yet finalized or frozen in `core/models.py`; no CSV/SQLite feed loader yet. |
| **CI & Test Evidence** | **READY** | CI run `48958345400` passed on current HEAD `76a9fcd`; local suite `150 passed` (`core/` 95%, total 91%); T07–T15 accurately marked `NOT RUN`. |
| **Supply Chain** | **READY** | CycloneDX 1.6 SBOM + sanitized `dependency-licenses.json` verified clean (`0` local paths, `0` secrets); automated regression tests in `test_supply_chain.py`. |
| **PHASE 3 Scope** | **CONDITIONALLY READY** | Roadmap, state machines, and high-level interfaces exist, **but** pre-implementation design gaps block immediate coding: SQLite DDL/persistence schema, multi-TF `SetupOrchestrator` contract, missing formula parameters in `Engine 06/07`, and T09–T11 Fake/Paper Execution Port boundary. |
| **Trading Safety** | **READY** | Core Domain isolated from MT5/data/execution; zero order code; `live` mode & `allow_live` blocked by `ConfigError` and tested. |
| **Handover** | **READY** | Complete handover package (`docs/handover-r05.md` and `docs/phase-3-readiness-r05.md`) establishes exact starting point, rules, and risks. |

---

## 9. Blockers and Risks

### Blockers / Pre-Code Conditions for PHASE 3
1. **B-01 — Missing SQLite Persistence & Recovery Schema:** `docs/roadmap.md` and `docs/test-plan.md` (T10, T11) require SQLite persistence, audit logging, idempotency key storage, and restart recovery in PHASE 3, yet no schema/DDL specification or `SetupStore` contract exists.
2. **B-02 — `SymbolSpec` Cost & Precision Metadata Dropped:** `data/symbols.py` ignores `digits`, `spread`, `commission`, and `swap` from `BTCUSD.yaml`. Engine 07 (`plan` net R:R & volume rounding) and Engine 08 (`max_spread_atr`) require an explicit contract for where these values live.
3. **B-03 — Engine 06 / 07 Formula & State-Transition Ambiguities:**
   - `docs/formula-specification.md` §11 leaves `failed_continuation` (`0.3` hardcoded vs config), `box_break_retest` (box definition & retest tolerance), and `session_open` (which spread limit field applies) underspecified.
   - `Engine 07` needs exact rules mapping `ObjectiveConfig.target_model` (`structural` vs `risk_multiple` vs `mixed`) and `LocationResult.target_zones` (`1.272`/`1.618`) to `TradePlan.targets`, plus exact `PositionState` interaction between `partial_close`, `breakeven_at_r`, `trail_start_r`, and `trail_distance_r`.
4. **B-04 — Multi-Timeframe Orchestration Rule (`SetupOrchestrator`):** Need explicit specification for how `SetupOrchestrator.on_bar(ctx)` aligns `D1`/`H4`/`H1`/`M15`/`M5`/`M1` views across Engines 01–06 (e.g., whether Engine 01 evaluates `H1` while Engine 03/04 evaluate `M15` and Engine 05/06 evaluate `M5`/`M1`) and enforces higher-TF closed-bar precedence (`SPEC_V1` §6).

### Key Technical Risks (with `risk-register.md` cross-reference)
- **R-02 / R-03 (Look-ahead & Duplicate Order Risk, Severity 4):** Must be mitigated in PHASE 3 via pure trigger functions (`f(window)`), strict `available_time` checks on `SetupOrchestrator`, and transactional SQLite `client_order_id` uniqueness.
- **R-16 / Environment Risk (No Branch Protection):** `main` currently has no GitHub branch protection (`HTTP 404`), allowing direct pushes/force pushes without CI gating unless enabled by the owner.
- **Governance / Debt Risks:** Missing `tests/unit/test_architecture.py` (import isolation not CI-enforced), unused `numpy`/`pandas` runtime dependencies inflating install footprint, and `setuptools` `project.license` deprecation (`2027-Feb-18`).

---

## 10. Open Questions / Owner Decisions

Before coding PHASE 3, the project owner (`saridpol6-cpu`) should confirm:

1. **T09–T11 Execution Port Scope in PHASE 3 vs PHASE 5:** `docs/roadmap.md` places Paper Trading in PHASE 5, while `docs/test-plan.md` requires T09 (`paper adapter`), T10 (`duplicate order`), and T11 (`restart recovery with a fake broker`) in PHASE 3. Confirm that PHASE 3 should implement **only** the `ExecutionPort` protocol + deterministic in-memory `FakeBroker` / `PaperExecutionStub` needed to verify T09–T11 (deferring live/simulated paper runner & dashboard to PHASE 4/5).
2. **Engine 06 Trigger & Mode Scope:** Confirm whether PHASE 3 implements all 9 Mode A + Mode B triggers listed in `formula-specification.md` §11, and confirm exact parameter definitions for `box_break_retest`, `failed_continuation`, and `session_open`.
3. **Engine 07 Cost Source Priority:** Should Engine 07 compute costs (`spread`, `commission`, `slippage`) from `SymbolSpec` defaults, `MarketContext.spread`, `ObjectiveConfig`/`BacktestConfig`, or a precedence order between them?
4. **Portfolio Accounting Scope in Engine 08:** `configs/default.yaml` defines `max_open_positions: 1` and BTCUSD-first research scope, while Engine 08 checks `aggregate_exposure_pct` and `correlated_exposure_pct`. Confirm correlation-group / equity-source definition (`PortfolioState` inputs) for PHASE 3.
5. **Branch Protection on `main`:** Confirm whether to enable GitHub branch protection (`test (Python 3.11)` status check required, block force push, block branch deletion) now or keep direct-push workflow.
6. **Data Provider & Broker Terms (`risk-register.md` R-12, R-20):** Owner actions remain open for historical data provider terms (Phase 2/4) and broker algorithmic trading terms (before Phase 6).

---

## 11. Recommended Pre-Phase-3 Actions (Before Writing Engine 06–08 Code)

1. **Freeze PHASE 3 Data & Persistence Spec (`docs/`):**
   - Document SQLite schema (`setups`, `decisions`, `orders`, `positions`, `audit_log`), idempotency key constraints, and `SetupOrchestrator.recover()` semantics.
   - Extend `docs/engine-interfaces.md` and `docs/formula-specification.md` with exact PHASE 3 dataclasses, trigger parameter bindings, `TargetModel` / `Management` state rules, and `SetupOrchestrator` multi-TF assembly rules.
2. **Resolve `SymbolSpec` Cost/Precision Contract:** Decide and document how `digits`, `spread`, `commission`, and `swap` from `configs/symbols/*.yaml` propagate into `SymbolSpec` (and `config/loader.py` if needed).
3. **Add Mechanical Architecture Guard (`tests/unit/test_architecture.py`):** Implement the promised import-isolation test verifying Core Domain does not import `data`, `config`, `store`, `execution`, `persistence`, or `MetaTrader5`.
4. **Decide `ExecutionPort` Test Stub Boundary:** Agree on the fake/paper stub interface for T09–T11 so PHASE 3 exit criteria can be tested without implementing PHASE 5 paper trading or PHASE 6 MT5.

---

## 12. Explicit Recommendation

**Recommendation: CONDITIONAL GO**

- **Why not NO-GO?** The PHASE 2 Core Intelligence foundation (Engines 01–05, indicators, strict config, bar store, CLI, CI, SBOM, safety guards) is verified, cleanly structured, deterministic, and well-tested (`150 passed`, `95%` `core/` coverage, CI `48958345400` `success`).
- **Why not unconditional GO?** Starting Engine 06–08 implementation immediately without closing the SQLite schema, `SymbolSpec` discarded fields, Engine 06/07 formula ambiguities, and `SetupOrchestrator` multi-TF rules would force ad-hoc assumptions inside trading/risk code.
- **Condition to proceed:** Close Sections 10 and 11 (owner decisions + contract/schema specification update) as the first step of PHASE 3 planning before writing Engine 06–08 code.

---

## 13. Evidence Links and Commit SHAs

- Repository: https://github.com/saridpol6-cpu/SARIDPOL-VISTA
- Audited `main` HEAD (R04): [`76a9fcdaf3ace6d569ea0482f276173872e84b5e`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/commit/76a9fcdaf3ace6d569ea0482f276173872e84b5e)
- R03 Docs Finalization: [`de06b442f71d4c46bc708a6378605d646c871cf5`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/commit/de06b442f71d4c46bc708a6378605d646c871cf5)
- R02 F-07 Implementation (Clean-Clone Verified): [`c47cd1def69a5469a4534426d72fb8ca81b9531e`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/commit/c47cd1def69a5469a4534426d72fb8ca81b9531e)
- PHASE 2 Audit Remediation (Latest `src/` Change): [`96829e30b5737f7173bef436fdde34473dca0f57`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/commit/96829e30b5737f7173bef436fdde34473dca0f57)
- Latest CI Run on `76a9fcd`: [`48958345400`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48958345400) (`success`)
- CI Run on `c47cd1d`: [`48956842212`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48956842212) (`success`)

---

## 14. Audit Limitations

- R05 is a read-only audit; no new clean-clone test was executed on `76a9fcdaf3ace6d569ea0482f276173872e84b5e` (most recent clean clone remains `c47cd1def69a5469a4534426d72fb8ca81b9531e`).
- Test categories T07–T15, resource benchmarks W1–W6, and backtesting do not exist yet and remain `NOT RUN`.
- `pyproject.toml` `project.license` deprecation (`2027-Feb-18`) and dependency license legal review were observed but not modified in R05.
- This document records the audited parent SHA `76a9fcdaf3ace6d569ea0482f276173872e84b5e` and does not embed the SHA of the R05 commit that creates it.
