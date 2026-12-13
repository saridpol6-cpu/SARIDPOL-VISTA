# Changelog

All notable changes to SARIDPOL VISTA are recorded in this file.

Format: [Keep a Changelog](https://keepachangelog.com/) style.
Timestamps are ISO 8601 in the project timezone `Asia/Bangkok` with offset
`+07:00`. Times are read from the development machine clock, never guessed.

---

## [0.3.1-r09] - 2026-12-13T17:54:35+07:00

R09 — MT5 Strategy Tester Validation (non-executing prototype only).
No Python runtime logic, risk rules, `.mq5` source, `.ex5` binary, dependencies,
or safety defaults (`VISTA_MODE_SIGNAL_ONLY`, `InpEnableExecution=false`,
`allow_live: false`) were modified. Zero live or demo orders were sent.

### Added

- `docs/r09-strategy-tester-report.md` — full R09 validation matrix, findings
  (`R09-F01`–`F03`), and proposal to connect Python Engines 01–08.
- `docs/handover-r09.md` — R09 handover and next bounded increment (R10).
- `mt5/evidence/r09/` — sanitized Tester log excerpt (`r09_tester_log_excerpt.txt`)
  and 3 MT5-generated PNG charts (`r09_30d_default.png`, `r09_30d_spread2500.png`,
  `r09_90d_spread2500.png`).

### Changed

- `README.md`, `README.th.md`, `docs/roadmap.md`: updated Milestone C to
  **PASS (R09 headless Strategy Tester; live chart attach NOT RUN)** and kept
  explicit boundaries (no Python↔MT5 bridge, no strategy profitability claim).

### Real Strategy Tester Evidence (`Exness-MT5Trial6`, `BTCUSDm`, `M5`, `100%` Quality)

- MetaEditor64 `5.0.0.6380` compile check: `0 errors, 1 warnings` (`1124 ms`).
- **30D Default (`InpMaxSpreadPoints=100`):** `8,638` bars, `WARN=8,638`
  (spread `640–1,920` pts > `100`), `ERROR=0`, `0` trades (`22.22s`).
- **30D (`InpMaxSpreadPoints=2500`):** `8,638` bars, `INFO=8,640`, `WARN=0`,
  `ERROR=0`, `BULL=2,534 / BEAR=3,438 / WAIT=2,666`, `0` trades (`7.11s`).
- **90D (`InpMaxSpreadPoints=2500`):** `25,914` bars, `INFO=25,916`, `WARN=0`,
  `ERROR=0`, `BULL=8,594 / BEAR=9,151 / WAIT=8,169`, `0` trades (`7.12s`).

---

## [0.3.1-r08-2] - 2026-12-13T16:33:18+07:00

R08.2 — Final Documentation & Repository Status Closure (docs-only).
No Python runtime logic, risk rules, configuration defaults, SQLite behaviour,
`.mq5` source, `.ex5` binary, dependencies, or CI workflow semantics were changed.
**R09 was not started.**

### Changed

- `README.md`, `README.th.md`: clearly separated latest repository HEAD
  (tracked on GitHub `main`), R08 runtime baseline (`d495613`), and R08.1
  documentation audit (`faf3cab`); added re-verified R08.1 CI run `48981795964`
  (#12, `success`) and explicit note that CI does not prove MT5 Strategy Tester,
  broker connectivity, or profitability; updated branch-protection observation
  date to `2026-12-13T16:33+07:00`.
- `docs/roadmap.md`: updated stale `Version 1.1` / `R07.1` header to
  `Version 1.2 — 2026-12-13T16:33:18+07:00` aligned with R08.2.

### Added

- `docs/handover-r08-2.md`: R08.2 closure handover recording verified R08.1 CI
  evidence, branch-protection API result, re-verified EA SHA-256 hashes, safety
  defaults, remaining blockers, and next bounded task (R09).

### Verification (2026-12-13T16:33+07:00, read-only)

- R08.1 CI re-verified via `gh run view 48981795964`: workflow `CI` #12,
  `status: completed`, `conclusion: success`, `headSha: faf3cab0ed47e8c42d2c5a6cf27ad4f7bbc14254`,
  job `test (Python 3.11)` `completed / success` (`2026-12-12T13:49:31Z`).
- Branch protection re-checked via `gh api`: `branches/main` ->
  `protected: false`; `branches/main/protection` -> `HTTP 404: Branch not protected`;
  `rulesets` -> `[]`. `DEC-05` remains open for owner action.
- EA artifact SHA-256 re-verified via `Get-FileHash`: `.mq5` =
  `93345FFD7D95858E6D0B74FBFA76DD3C44E19EFA34CFBAA235C6BFBC48E5C49D`, `.ex5` =
  `3516054D9E2CA25B3802D7FA5D09A06D085DC4FC383754D1A873A3871023A704`.
- Prior R08.1 local test record (`170 passed in 3.02s`, 86% coverage) preserved
  as historical evidence (not re-run in R08.2). Final R08.2 CI verified on GitHub
  Actions after push.

---

## [0.3.1-r08-1] - 2026-12-12T20:38:51+07:00

R08.1 — Documentation Consistency & Repository Integrity Audit (docs-only).
No Python runtime logic, risk rules, SQLite behaviour, `.mq5` source, `.ex5`
binary, dependencies, or CI workflow semantics were changed.

### Changed

- `README.md`, `README.th.md`: reconciled current status, implemented feature
  lists, directory trees, test instructions, and known limitations with R08
  (`d495613`); explicitly preserved limitations (no Python-to-MQL5 bridge yet,
  MT5 Strategy Tester / Demo Forward Test **NOT RUN**, `InpEnableExecution = false`).
- `ARCHITECTURE.md`: updated §6 Layer Status table to reflect R08 Engines 06–08,
  SQLite `OrderIntent` persistence, test-only `FakeBroker`, and compiled MT5
  prototype (`Strategy Tester NOT RUN`).
- `docs/roadmap.md`: updated PHASE 3 heading and Milestone summary table to
  `IN PROGRESS (R08)`.

### Added

- `docs/handover-r08-1.md`: R08.1 integrity audit record, SHA-256 verification,
  and pre-R09 status.

### Verification (2026-12-12, Windows, Python 3.11.9)

- R08 CI verified on `d495613ac2eb1ad6e8868565e5f65a8cdb10fe48`: run
  `48976974223` (`success`, `37s`).
- Artifact SHA-256 verified against `mt5/Experts/SARIDPOL_VISTA_R08.{mq5,ex5}`.
- Local tests: `.\.venv\Scripts\python.exe -m pytest --cov=saridpol_vista --cov-report=term-missing`
  -> **`170 passed in 3.02s`**, **86%** coverage (`2863` stmts, `396` missed);
  `scripts\run_vertical_slice_demo.py`, `vista --version`, and
  `vista --check-config configs\default.yaml` -> exit `0`.

---

## [0.3.1-r08] - 2026-12-12T19:56:50+07:00

R08 — First Executable Vertical Slice & Compiled MT5 EA Prototype.
Owner approved **`DEC-01`–`DEC-04` = Option A** (`DEC-05`/`DEC-06` remain
unresolved). No live or demo broker orders were sent. No dependencies changed.

### Added

- **Python Vertical Slice (DEC-01..DEC-04 Option A):**
  - `src/saridpol_vista/core/engines/entry.py` (Engine 06 `v1.0.0`) — all 9
    pure deterministic Mode A / Mode B trigger predicates with provisional
    research config fields in `config/schema.py` & `configs/default.yaml`.
  - `src/saridpol_vista/core/engines/objective.py` (Engine 07 `v1.0.0`) —
    `plan()` (DEC-03 no-double-counting cost precedence, `net_rr`) and
    `manage()` (stop-first tie-break, `volume_step` partial-close rounding,
    monotonic stop guard).
  - `src/saridpol_vista/risk/supervisor.py` (Engine 08 `v1.0.0`) — full
    fail-closed `PortfolioState` + all 12 risk gates in exact
    `state-machines.md` §4 order.
  - `src/saridpol_vista/execution/{ports,fake_broker}.py` — `ExecutionPort`
    protocol and deterministic test-only `FakeBroker`.
  - `src/saridpol_vista/persistence/sqlite_store.py` — WAL/FULL SQLite
    persistence for `order_intents`, `risk_reservations`, `audit_log`,
    `processed_events`, persist-before-submit, and restart reconciliation.
  - `src/saridpol_vista/strategy/pipeline.py` and
    `scripts/run_vertical_slice_demo.py` — end-to-end synthetic demo pipeline.
- **MT5 EA Prototype (Real MetaEditor64 Build):**
  - `mt5/Experts/SARIDPOL_VISTA_R08.mq5` (SHA-256:
    `93345FFD7D95858E6D0B74FBFA76DD3C44E19EFA34CFBAA235C6BFBC48E5C49D`)
  - `mt5/Experts/SARIDPOL_VISTA_R08.ex5` (`26668` bytes, SHA-256:
    `3516054D9E2CA25B3802D7FA5D09A06D085DC4FC383754D1A873A3871023A704`)
  - `mt5/README.md` — reproducible MetaEditor64 build record.
  - Compiled with **MetaEditor64 `5.0.0.6380`**: **`0 errors, 1 warnings`**
    (`833 ms elapsed`, `X64 Regular`). Safe defaults: `VISTA_MODE_SIGNAL_ONLY`,
    `InpEnableExecution = false`. No `OrderSend` / `CTrade` called.
- **Tests:** `tests/unit/test_architecture.py`, `test_symbol_metadata.py`,
  `test_engine_entry.py`, `test_engine_objective.py`, `test_engine_risk.py`,
  `tests/integration/test_vertical_slice.py`.
- **Docs:** `docs/handover-r08.md`.

### Changed

- `src/saridpol_vista/errors.py`: added `BrokerTimeout`, `BrokerRejection`,
  `RiskBlocked`.
- `src/saridpol_vista/data/{models,symbols}.py`: extended `SymbolSpec` with
  backward-compatible `digits`, `point_size`, `SpreadSpec`, `CommissionSpec`,
  `SwapSpec`, and strict `tick_value > 0` / `volume_min > 0` validation.
- `src/saridpol_vista/config/schema.py`, `configs/default.yaml`: added
  provisional Engine 06 trigger parameters.
- `docs/phase-3-decision-register-r06.md`: recorded owner approval of
  `DEC-01`–`DEC-04` (Option A).
- `docs/roadmap.md`, `README.md`, `README.th.md`: updated Milestone A (`PASS`),
  Milestone B (`PASS` synthetic), Milestone C (`compiled; Tester NOT RUN`).

### Tests & Verification (2026-12-12, Windows, Python 3.11.9)

- `.venv\Scripts\python.exe -m pytest --cov=...` -> **`170 passed in 2.82s`**,
  **86%** coverage across all 8 layers (`2811` stmts, `390` missed).
- `.venv\Scripts\python.exe scripts\run_vertical_slice_demo.py` -> exit `0`.
- `vista --version` and `vista --check-config configs/default.yaml` -> exit `0`.
- **MT5 Strategy Tester / Attach / Demo Forward Test:** **NOT RUN** in R08.

### Commit

- Parent commit (`origin/main` before R08): `9460f13385cb390071420440b1ee4b656153f44f`
- Live trading remains disabled by default.

---

## [0.3.1-align-r07-1] - 2026-12-12T19:34:45+07:00

Documentation Alignment & Delivery Acceleration (Revision R07.1):
documentation-only alignment. No file under `src/`, `tests/`, `scripts/`,
`configs/`, `sbom/` or `.github/` was modified; no dependency changed; no
`.mq5`/`.ex5` exists yet; package version stays `0.3.1`.

### Added

- `docs/delivery-acceleration-plan-r07-1.md` — concise Milestones A–E plan
  explicitly defining the final product as a working, MetaEditor-compiled
  **MetaTrader 5 Expert Advisor (`.mq5` / `.ex5`)** with risk-gated order
  execution, prioritizing an early **MT5 Strategy Tester** prototype before
  dashboard or optional features.
- `docs/handover-r07-1.md` — verified R07 CI evidence (`48973413557`),
  unresolved `DEC-01`–`DEC-06`, and the bounded next coding increment
  (**Milestone B: Executable Python Vertical Slice**).

### Changed

- `docs/roadmap.md`: version `1.1`, explicitly defines the final MT5 EA
  (`.mq5`/`.ex5`) product objective and adds the compact Milestones A–E
  progress table.
- `README.md` and `README.th.md`: aligned final MT5 EA product objective,
  updated latest verified CI to **R07 run `48973413557` (`success` on
  `3480782`)**, updated baseline HEAD to `34807820d9467c2d4d93f4916ea8b0b4755a60d0`,
  timestamp `2026-12-12T19:34:45+07:00 (Asia/Bangkok)`, and added R07.1 links.
- `CHANGELOG.md`: added this R07.1 entry preserving all prior history.

### CI Evidence (re-verified directly from GitHub before R07.1)

- R07 commit `34807820d9467c2d4d93f4916ea8b0b4755a60d0`:
  run [`48973413557`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48973413557)
  -> `completed` / **`success`** (11/11 steps passed, finished
  `2026-12-12T12:19:58Z` / `19:19:58+07:00`).
- Branch protection on `main`: re-verified `HTTP 404: Branch not protected`.

### Commit

- Parent commit (`origin/main` before R07.1): `34807820d9467c2d4d93f4916ea8b0b4755a60d0`
- This commit records its parent SHA only and does not embed its own SHA.
- **No `.mq5`/`.ex5` created and no MT5 test executed yet.** PHASE 3 runtime
  implementation has **not** started. Live trading is disabled by default.

---

## [0.3.1-gate-r07] - 2026-12-12T19:18:28+07:00

Owner Decision Closure & PHASE 3 Implementation Gate (Revision 07):
documentation audit, owner-decision packaging, and bilingual README alignment
only. No file under `src/`, `tests/`, `scripts/`, `configs/`, `sbom/` or
`.github/` was modified; no dependency changed; package version stays `0.3.1`.
**PHASE 3 runtime implementation has NOT started.**

### Added

- `docs/phase-3-owner-decision-brief-r07.md` — structured decision briefs for
  unresolved `DEC-01` through `DEC-06` (`OWNER DECISION REQUIRED`), detailing
  options, trade-offs, recommended safe defaults, consequences, and evidence
  references without fabricating owner approval.
- `docs/phase-3-readiness-gate-r07.md` — R06 integrity verification,
  discrepancy register (`DISC-01`–`DISC-04`), cross-decision dependency analysis,
  and 12-item PHASE 3 implementation gate table.
- `docs/handover-r07.md` — R07 owner/developer handover summary.
- `README.th.md` — Thai (`ภาษาไทย`) project front page mirroring `README.md`
  structure, current implementation vs design status, safety rules, and
  documentation map, with reciprocal links to/from `README.md`.

### Changed

- `README.md`: added reciprocal link to `README.th.md`, updated status table for
  `05b23461b15d2ac19cf6f151cdfe9c843904b6b9` (HEAD before R07), CI run
  `48972071844`, R07 gate status, timestamp `2026-12-12T19:18:28+07:00 (Asia/Bangkok)`,
  and fixed minor stale text (`DISC-01`–`DISC-03`: PHASE 2 CLI note, clean-clone
  cadence & timestamp `16:17+07:00`).
- `CHANGELOG.md`: added this R07 entry preserving all historical records.

### Verification (read-only on `05b23461b15d2ac19cf6f151cdfe9c843904b6b9`, 2026-12-12T19:18:28+07:00)

- `.venv\Scripts\python.exe -m pytest` -> **`150 passed in 0.71s`** (existing
  PHASE 2 + supply-chain tests only; PHASE 3 tests are NOT IMPLEMENTED / NOT RUN).
- `.venv\Scripts\vista.exe --version` -> `SARIDPOL VISTA 0.3.1 (PHASE 2 - core intelligence (audit remediation))` (exit `0`).
- `.venv\Scripts\vista.exe --check-config configs/default.yaml` -> `config OK: configs/default.yaml` (exit `0`).
- `.venv\Scripts\python.exe scripts\sanitize_sbom.py --check` -> `OK` on both `sbom/` files (exit `0`).
- Branch protection & rulesets re-checked via GitHub API -> `HTTP 404: Branch not protected`, `rulesets: []`.
- Clean clone was **not** re-run on `05b2346` or R07 (docs-only); latest
  clean-clone evidence remains `c47cd1def69a5469a4534426d72fb8ca81b9531e` (`16:17+07:00`).

### CI Evidence (verified on parent R06 commit before R07)

- Run [`48972071844`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48972071844)
  on `05b23461b15d2ac19cf6f151cdfe9c843904b6b9`: `completed` / **`success`**
  (36s, 11/11 steps passed).

### Commit

- Parent commit (`origin/main` before R07): `05b23461b15d2ac19cf6f151cdfe9c843904b6b9`
- This commit records its parent SHA only and does not embed its own SHA.
- PHASE 3 runtime implementation has **not** started. Live trading is **not** enabled.

---

## [0.3.1-design-r06] - 2026-12-12T19:01:14+07:00

PHASE 3 Pre-Implementation Design & Contract Closure (Revision 06):
documentation and design only. No file under `src/`, `tests/`, `scripts/`,
`configs/`, `sbom/` or `.github/` was modified; no dependency changed; package
version stays `0.3.1`. Verdict: **CONDITIONAL DESIGN READY**.

### Added

- `docs/phase-3-preimplementation-design-r06.md` — main PHASE 3 design package,
  R05 findings disposition, `tests/unit/test_architecture.py` & structured
  logging specs, implementation gates, and final **CONDITIONAL DESIGN READY**
  verdict.
- `docs/phase-3-data-contracts-r06.md` — Workstreams A–E contracts:
  `SymbolSpec` precision/cost extensions, 6-timeframe `SetupOrchestrator`,
  Engine 06 (`failed_continuation`, `box_break_retest`, `session_open`, Mode A/B),
  Engine 07 (`TradePlan`, `net_rr`, partial-close rounding, monotonic stop,
  same-bar tie-break), and Engine 08 (12-gate fail-closed risk supervisor &
  `RiskReservation`).
- `docs/phase-3-sqlite-design-r06.md` — Workstream F proposed 13-table SQLite
  DDL (documentation only), WAL/FULL durability settings, migration integrity,
  transaction boundaries, idempotency, and restart-recovery queries.
- `docs/phase-3-test-matrix-r06.md` — Workstream H traceable test matrix
  (`SYM-*`, `MTF-*`, `T07-*`..`T11-*`, `SQL-01`, `ARCH-01`, `LOG-01`), every
  case explicitly marked `DESIGNED — NOT IMPLEMENTED / NOT RUN`.
- `docs/phase-3-decision-register-r06.md` — Owner Decision Register
  (`DEC-01`–`DEC-15`, including `DEC-01`–`DEC-06` `OWNER DECISION REQUIRED`).
- `docs/handover-r06.md` — R06 developer handover addendum preserving R05
  evidence untouched.

### Changed

- `ARCHITECTURE.md`: updated stale section 6 to distinguish Implemented
  (PHASE 2), Designed (R06), and Planned / Not Implemented (PHASE 4–6).
- `README.md`: updated status table for baseline `bad2bab8349ebd9c9501d596d80899dd71123464`,
  verified CI run `48967670967`, R06 design verdict (`CONDITIONAL DESIGN READY`),
  timestamp `2026-12-12T19:01:14+07:00 (Asia/Bangkok)`, and Documentation Map.
- `CHANGELOG.md`: added this R06 entry preserving all historical records.

### Verification

- Verified existing runtime code unaffected: `pytest` (`150 passed`, no new R06
  runtime tests), `vista --version`, `vista --check-config configs/default.yaml`,
  `git diff --check`, Markdown link check, and secret/path hygiene scan.
- Branch protection on `main`: re-checked via GitHub API -> `HTTP 404: Branch
  not protected`.
- R06 design itself is documentation-only and is **not** runtime-tested.

### Commit

- Parent commit (`origin/main` before R06): `bad2bab8349ebd9c9501d596d80899dd71123464`
- Verified CI on parent `bad2bab`: run [`48967670967`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48967670967) (`completed` / **`success`**).
- This commit records its parent SHA only and does not embed its own SHA.
- PHASE 3 runtime implementation has **not** started. Live trading is **not** enabled.

---

## [0.3.1-handover-r05] - 2026-12-12T18:08:48+07:00

Repository Handover & PHASE 3 Readiness Audit (Revision 05): read-only audit
and documentation handover only. No file under `src/`, `tests/`, `scripts/`,
`configs/`, `sbom/` or `.github/` was modified; no dependency changed; package
version stays `0.3.1`.

### Added

- `docs/phase-3-readiness-r05.md` — full PHASE 3 Readiness Assessment
  (**CONDITIONAL GO**) covering verified repository state, source-level audit of
  Engines 01-05, architecture/data-contract findings (`SymbolSpec` dropped fields
  `digits`/`spread`/`commission`/`swap`, missing `test_architecture.py`, missing
  SQLite DDL & multi-TF `SetupOrchestrator` rules, Engine 06/07 formula gaps),
  readiness scoring matrix, blockers, owner decisions, and pre-PHASE-3 actions.
- `docs/handover-r05.md` — developer handover package with verified commit
  checkpoints, module map, engine entry points, setup/test commands, secret
  rules, CI verification, technical debt, and safe starting point.

### Changed

- `README.md`: updated status table for `76a9fcdaf3ace6d569ea0482f276173872e84b5e`
  (HEAD before R05), verified CI run `48958345400`, R05 readiness status
  (**CONDITIONAL GO**), timestamp `2026-12-12T18:08:48+07:00 (Asia/Bangkok)`,
  and added links in Documentation Map.
- `CHANGELOG.md`: added this R05 entry preserving all prior history.

### Verification (read-only on `76a9fcdaf3ace6d569ea0482f276173872e84b5e`, 2026-12-12T18:08:48+07:00)

- `.venv\Scripts\python.exe -m pytest --cov=src/saridpol_vista/core --cov=src/saridpol_vista/config --cov=src/saridpol_vista/data --cov=src/saridpol_vista/store --cov-report=term-missing`
  -> **150 passed in 2.03s**, 0 failed, 0 skipped; **91%** (`1853` stmts, `170` missed).
- `.venv\Scripts\python.exe -m pytest --cov=src/saridpol_vista/core --cov-report=term`
  -> **150 passed in 1.92s**; **95%** (`1304` stmts, `63` missed).
- `vista --version` -> `SARIDPOL VISTA 0.3.1 (PHASE 2 - core intelligence (audit remediation))` (exit `0`).
- `vista --check-config configs/default.yaml` -> `config OK: configs/default.yaml` (exit `0`).
- `python scripts/sanitize_sbom.py --check` -> `OK` for both `sbom/` files (exit `0`).
- Secret scan across repository files -> `0` hits.
- `git diff -- src/ tests/ scripts/ configs/ sbom/ .github/` -> empty.
- Clean clone was **not** re-run on `76a9fcd` or R05; latest clean-clone evidence
  remains `c47cd1def69a5469a4534426d72fb8ca81b9531e` (150 passed, 91% coverage).

### CI Evidence (verified from GitHub before R05 commit)

- Run [`48958345400`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48958345400)
  on `76a9fcdaf3ace6d569ea0482f276173872e84b5e`: `completed` / **`success`**
  (11/11 steps passed, finished `2026-12-12T09:34:05Z` / `16:34:05+07:00`).

### Commit

- Parent commit (`origin/main` before R05): `76a9fcdaf3ace6d569ea0482f276173872e84b5e`
- This commit records its verified parent SHA only and does not embed its own SHA.
- PHASE 3 has **not** started. Live trading is **not** implemented/enabled.

---

## [0.3.1-audit-r04] - 2026-12-12T16:32:59+07:00

Final Repository Documentation Audit (Revision 04): documentation evidence
alignment only. No file under `src/`, `tests/`, `scripts/`, `sbom/` or
`.github/` was modified; no dependency changed; package version stays `0.3.1`.

### Changed

- `README.md`: separated repository HEAD before R04
  (`de06b442f71d4c46bc708a6378605d646c871cf5`), latest engine/source-code commit
  (`96829e30b5737f7173bef436fdde34473dca0f57`), latest cleanup/supply-chain
  commit (`c47cd1def69a5469a4534426d72fb8ca81b9531e`), latest clean-clone tested
  commit (`c47cd1def69a5469a4534426d72fb8ca81b9531e`), and latest verified CI
  run (`48957544765` on `de06b442`). Updated timestamp to
  `2026-12-12T16:32:59+07:00 (Asia/Bangkok)`.
- `CHANGELOG.md`: added this R04 entry recording verified CI run `48957544765`
  on `de06b442` without rewriting prior entries or embedding this commit's own
  SHA.
- `docs/dev-environment.md`: extended the chronological evidence timeline to
  record docs-only checkpoint `de06b442` (CI `48957544765` `success`) and R04
  audit, explicitly separating local, clean-clone and CI evidence.

### Verified Evidence (re-queried from GitHub)

- `git diff --stat 96829e30..de06b442 -- src/` -> empty (no engine/source
  changes since PHASE 2 audit remediation `96829e30`).
- CI run [`48957544765`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48957544765)
  on `de06b442f71d4c46bc708a6378605d646c871cf5`: `completed` / **`success`**
  (all 11 steps succeeded, finished `2026-12-12T09:25:37Z` / `16:25:37+07:00`).
- CI run [`48956967949`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48956967949)
  on `22aad8938c619bbb780ee2b768b131ba4cb8b05b`: `completed` / **`success`**.
- CI run [`48956842212`](https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48956842212)
  on `c47cd1def69a5469a4534426d72fb8ca81b9531e`: `completed` / **`success`**.
- Branch protection on `main`: re-checked via GitHub API -> `HTTP 404: Branch
  not protected`.
- Clean clone: **not** re-run for R04 (docs-only); latest clean-clone evidence
  remains `c47cd1def69a5469a4534426d72fb8ca81b9531e` (150 passed, 91% coverage,
  CLI exit 0, sanitizer check exit 0).

### Commit

- Parent commit (`origin/main` before R04): `de06b442f71d4c46bc708a6378605d646c871cf5`
- This R04 commit records its parent SHA only; it does not embed its own SHA.
- PHASE 3 has **not** started. Live trading is **not** implemented/enabled.

---

## [0.3.1-cleanup-r03] - 2026-12-12T16:24:28+07:00

Cleanup R02 Documentation Finalization (Revision 03): documentation consistency
and evidence verification only. No file under `src/` was modified, no dependency
changed, and the package version stays `0.3.1`.

### Changed

- `README.md` (F-08 finalization): replaced ambiguous “Latest commit verified”
  label with separate non-self-referential fields for the latest verified
  implementation/cleanup commit (`c47cd1def69a5469a4534426d72fb8ca81b9531e`),
  the previous documentation checkpoint (`22aad8938c619bbb780ee2b768b131ba4cb8b05b`),
  their respective GitHub Actions CI runs (`48956842212` and `48956967949`),
  and the exact commit tested by the clean clone (`c47cd1d`). Note: a commit
  cannot contain its own SHA in its committed file contents.
- `CHANGELOG.md`: added this R03 entry and clarified the R02 commit and CI
  provenance without rewriting historical entries.
- `docs/dev-environment.md`: distinguished the clean-clone target (`c47cd1d`) from
  the later docs-only checkpoint (`22aad89`) and recorded verified CI run
  `48956967949`.

### Verification (working tree before commit)

- `python scripts/sanitize_sbom.py --check` -> `OK` for both `sbom/` files (exit `0`).
- Deep SBOM scan (Windows/Unix paths, `file:///`, `.venv`, `site-packages`,
  `Antigravity`, token/key patterns) -> `CLEAN` for both `sbom/` files.
- `python -m pytest` -> `150 passed in 0.72s` (exit `0`).
- `vista --version` -> `SARIDPOL VISTA 0.3.1 (PHASE 2 - core intelligence (audit remediation))` (exit `0`).
- `vista --check-config configs/default.yaml` -> `config OK: configs/default.yaml` (exit `0`).
- `git diff -- src/` -> empty (Engines 01-05 unchanged).
- Clean-clone test was **not** re-run for this docs-only commit; the latest
  clean-clone evidence remains `c47cd1def69a5469a4534426d72fb8ca81b9531e`
  (150 passed, 91% coverage, exit `0`).

### CI Evidence (verified from GitHub)

- Implementation/cleanup commit `c47cd1def69a5469a4534426d72fb8ca81b9531e`:
  run `48956842212` (`test (Python 3.11)`) -> `completed` / **`success`**.
  https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48956842212
- Previous documentation checkpoint `22aad8938c619bbb780ee2b768b131ba4cb8b05b`:
  run `48956967949` (`test (Python 3.11)`) -> `completed` / **`success`**
  (all 11 steps succeeded, finished `2026-12-12T09:19:19Z` / `16:19:19+07:00`).
  https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48956967949

### Commit

- Parent / previous documentation checkpoint: `22aad8938c619bbb780ee2b768b131ba4cb8b05b`
- Latest verified implementation/cleanup commit: `c47cd1def69a5469a4534426d72fb8ca81b9531e`
- Branch: `main`, repository: `https://github.com/saridpol6-cpu/SARIDPOL-VISTA`
- This R03 commit records the verified parent/checkpoint SHAs only; it does not
  embed its own SHA.
- PHASE 3 has **not** started. Live trading is **not** enabled.

---

## [0.3.1-cleanup-r02] - 2026-12-12T16:18:21+07:00

Repository cleanup R02 (F-07, F-08, F-09): supply-chain sanitization, automated
hygiene tests and documentation accuracy. No file under `src/` was modified, so
no formula, threshold, state machine or engine behaviour changed. The package
version stays `0.3.1`.

### Added

- `scripts/sanitize_sbom.py` — reproducible sanitizer and `--check` validator
  that removes machine-specific absolute paths (`LicenseFile`, `NoticeFile` and
  `file:///` source URIs) from `sbom/` JSON files and clears bogus compiled
  `.pyc` bytecode text accidentally captured by `pip-licenses`.
- `tests/unit/test_supply_chain.py` — 5 pytest checks verifying valid JSON,
  required metadata fields, absence of `LicenseFile`/`NoticeFile`, absence of
  `.pyc` bytecode in `LicenseText`, and absence of machine-specific local paths
  in `sbom/dependency-licenses.json` and `sbom/saridpol-vista.cdx.json`.

### Changed

- `sbom/dependency-licenses.json`: sanitized with `scripts/sanitize_sbom.py`
  (95 changes: removed 47 `LicenseFile` fields, 47 `NoticeFile` fields, and 1
  bogus `.pyc` `LicenseText` entry for `cyclonedx-python-lib`). License
  identifiers, package names, versions, URLs and valid license/notice text were
  preserved unchanged.
- `sbom/saridpol-vista.cdx.json`: sanitized with `scripts/sanitize_sbom.py`
  (1 change: removed local `file:///D:/Antigravity/SARIDPOL-VISTA` external
  reference on component `saridpol-vista`).
- `docs/license-report.md`: version 1.2, documents `scripts/sanitize_sbom.py`,
  the `.pyc` license-file quirk for `cyclonedx-python-lib`, and clarifies that
  permissive license identifiers are not by themselves legal clearance.
- `README.md` (F-08): updated verified commit SHA, Bangkok timestamp, CI run ID,
  SBOM sanitization status and fresh-clone test result.
- `docs/dev-environment.md` (F-09): added clean-clone record at `c47cd1d`,
  updated Git version observed during clean clone, and documented
  `scripts/sanitize_sbom.py`.

### Fixed

- **F-07**: Removed all Windows absolute paths, virtual-environment paths and
  local `file:///` source URIs from `sbom/dependency-licenses.json` and
  `sbom/saridpol-vista.cdx.json`; protected by `tests/unit/test_supply_chain.py`.
- **F-08**: Updated `README.md` to reference the actual verified remote commit
  `c47cd1def69a5469a4534426d72fb8ca81b9531e` with an Asia/Bangkok timestamp.
- **F-09**: Recorded Cleanup R02 changes, tests, coverage, CLI results, CI run
  and clean-clone evidence in `CHANGELOG.md` and `docs/dev-environment.md`.

### Tests

Local working-tree run (2026-12-12T16:16+07:00, Windows, Python 3.11.9):

```
.venv\Scripts\python.exe -m pytest --cov=src/saridpol_vista/core --cov=src/saridpol_vista/config --cov=src/saridpol_vista/data --cov=src/saridpol_vista/store --cov-report=term-missing
150 passed in 2.28s
TOTAL coverage: 91% (1853 statements, 170 missed)
```

- CLI: `vista --version` -> `SARIDPOL VISTA 0.3.1 (PHASE 2 - core intelligence (audit remediation))` (exit 0);
  `vista --check-config configs/default.yaml` -> `config OK: configs/default.yaml` (exit 0).
- Hygiene: `python scripts/sanitize_sbom.py --check` -> `OK` on both SBOM files (exit 0).
- Secret scan: 0 hits across repository files (excluding `.git`, `.venv`, caches).
- `src/` diff: empty (Engines 01-05 logic unchanged).
- Clean clone of `main` at `c47cd1def69a5469a4534426d72fb8ca81b9531e` in a
  temporary folder (2026-12-12T16:17+07:00, Windows, Python 3.11.9, Git
  2.56.1.windows.1): `git clone` -> venv -> `pip install -r requirements.txt` ->
  `pip install -e .` -> `pytest` with coverage -> `vista --version` ->
  `vista --check-config configs/default.yaml` ->
  `python scripts/sanitize_sbom.py --check`. Result: **150 passed in 2.67s**,
  0 failures, 0 errors, 0 skipped; 91% coverage (1853 statements, 170 missed);
  CLI exit 0; sanitize check exit 0; temporary clone removed cleanly.
- T07-T15: **NOT RUN** — Engines 06-08, backtest and broker adapters do not
  exist.

### CI

- Workflow: `.github/workflows/ci.yml`, job `test (Python 3.11)`.
- Run: `48956842212` on commit `c47cd1def69a5469a4534426d72fb8ca81b9531e`,
  conclusion **success**, all steps success (Set up job, Checkout, Set up
  Python, Install dependencies, Install package, Run tests, CLI smoke test,
  Upload test report, Post Set up Python, Post Checkout, Complete job).
- URL: https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48956842212
- Branch protection on `main`: **not configured** (HTTP 404 `Branch not protected`
  re-checked via GitHub API on 2026-12-12). No changes made without approval.

### Notes

- `setuptools` warned during editable install that `project.license` as a TOML
  table is deprecated (deadline 2027-Feb-18); deferred as a future maintenance
  item outside Cleanup R02 scope.
- Live execution remains blocked by default.
- PHASE 3 has **not** started. Engines 01-05 logic was not changed.

### Commit

- Cleanup R02 F-07 implementation commit: `c47cd1def69a5469a4534426d72fb8ca81b9531e`
- Parent commit (handover checkpoint): `4ed08e2d370e41e7ec6ab4ca2b6198acc05322b3`
- Branch: `main`, pushed to `https://github.com/saridpol6-cpu/SARIDPOL-VISTA`
- This changelog entry is recorded in the follow-up documentation commit on top
  of `c47cd1def69a5469a4534426d72fb8ca81b9531e`.

---

## [0.3.1-cleanup] - 2026-12-12T13:59:56+07:00

Repository cleanup R01: documentation, supply chain and CI only. No file under
`src/` was modified, so no formula, threshold, state machine or engine
behaviour changed. The package version stays `0.3.1` because the shipped code
is identical.

### Added

- `.github/workflows/ci.yml` — GitHub Actions CI on Python 3.11: install
  `requirements.txt`, install the package, run `pytest` with coverage, then the
  CLI smoke tests (`vista --version`, `vista --check-config
  configs/default.yaml`). Permissions are `contents: read`; no secret is used.
- `sbom/saridpol-vista.cdx.json` — CycloneDX 1.6 JSON SBOM generated with
  `cyclonedx-bom` 9.0.2 from the real development environment.
- `sbom/dependency-licenses.json` — license inventory generated with
  `pip-licenses` 5.5.5 from the same environment.

### Changed

- `README.md`: status table now states the CI, SBOM and fresh-clone status, the
  directory tree lists `sbom/` and the real CI workflow, the test section says
  how CI runs, and the document map lists the SBOM and the workflow.
- `docs/license-report.md`: version 1.1. The dependency table now holds the
  installed versions and license identifiers of this environment instead of
  planned ranges, and a new section documents how the SBOM is generated.
- `NOTICE` and `SECURITY.md`: the SBOM files exist now, and the security status
  describes the PHASE 2 runtime instead of the empty PHASE 1 tree.
- The editable install in the local virtual environment was refreshed from
  version `0.2.0` metadata to `0.3.1`. This is a local environment fix only; no
  committed file changed for it.

### Fixed

- Nothing in the source code. The cleanup found no code defect.

### Tests

Command: `.venv/Scripts/python -m pytest --cov=src/saridpol_vista/core
--cov=src/saridpol_vista/config --cov=src/saridpol_vista/data
--cov=src/saridpol_vista/store --cov-report=term`

Result (2026-12-12T13:56+07:00, Windows, Python 3.11.9):

```
145 passed in 1.83s
core/ + config/ + data/ + store/ coverage: 91% (1853 statements, 170 missed)
```

- CLI: `vista --version` printed `SARIDPOL VISTA 0.3.1` (exit 0);
  `vista --check-config configs/default.yaml` printed `config OK` (exit 0).
- Clean clone of `main` at `233e7b7` in a temporary folder
  (2026-12-12T14:03+07:00): `git clone` -> venv -> `pip install -r
  requirements.txt` -> `pip install -e .` -> `pytest` (junit) -> coverage ->
  `vista --version` -> `vista --check-config configs/default.yaml` -> check that
  `sbom/` and `.github/workflows/ci.yml` arrived. Result: 145 tests, 0 failures,
  0 errors, 0 skipped, 2.57 s; 91% total coverage; `SARIDPOL VISTA 0.3.1`;
  `config OK`; every step exit code 0. Record in `docs/dev-environment.md`.
- T07-T15: **NOT RUN** — engines 06-08, the backtest and the broker adapters do
  not exist.

### Notes

- The SBOM lists the full tested environment, so it also contains the test,
  packaging and audit tools (`pytest`, `coverage`, `cyclonedx-bom`,
  `pip-licenses`, `pip`, `setuptools`) and their dependencies. The runtime
  dependency set is NumPy, Pandas and PyYAML.
- `docs/license-report.md` records one weak-copyleft package in that toolchain
  (`fqdn`, MPL-2.0, a JSON-schema helper). No runtime dependency is copyleft.
- Live execution stays blocked in the configuration loader, by test.
- PHASE 3 has **not** started.

### CI

- Workflow: `.github/workflows/ci.yml`, job `test (Python 3.11)`.
- Run: `48944783128` on commit `233e7b7`, conclusion **success**, all 8 steps
  success (checkout, setup, install dependencies, install package, tests, CLI
  smoke, artifact upload, cleanup).
- URL: https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48944783128
- Branch protection on `main`: **not configured** (checked through the GitHub
  API on 2026-12-12, answer `Branch not protected`, no rulesets). The
  recommended settings are reported to the owner and are not applied without
  approval. Suggested values: require a pull request before merging, require
  the `test (Python 3.11)` status check, block force pushes, block branch
  deletion. The owner pushes to `main` directly today, so a mandatory pull
  request would change that workflow and needs a decision.

### Commit

- Cleanup R01 commit: `233e7b7c287e42fa599c9e2202a6fbb738a88d46`
- Branch: `main`, pushed to `https://github.com/saridpol6-cpu/SARIDPOL-VISTA`
- Remote `main` was read back after the push and pointed to the same commit.
- CI run `48944783128` passed on that commit.
- This changelog entry was completed in a documentation commit that records the
  CI run and the clean-clone result; that commit changes documents only.

---

## [0.3.1] - 2026-12-12T13:19:43+07:00

PHASE 2 audit remediation (F-01 to F-06 plus the unused EMA 200). No PHASE 3
work is included: Engine 06-08, the backtest, the dashboard and the broker
adapter still do not exist.

### Added

- `Session.continuous`, `Session.reset_time` and `Session.timezone`; a
  continuous session covers every weekday and resets once per day in its own
  timezone (F-01). `configs/symbols/BTCUSD.yaml` now declares one `crypto_24_7`
  session with a 00:00 UTC daily reset.
- `Zone.role` and the location result fields `entry_zones`, `target_zones`,
  `invalidation_zones`, `price_in_entry_zone`, `price_in_invalidation_zone`
  and `entry_eligible` (F-02).
- `ImpulseLeg` and `StructureResult.parent_leg` (F-04); `StructureEvent` now
  carries `parent_structure_id` and `swing_id` (F-03).
- `SpreadSnapshot` and `MarketContext.spread` (F-05); `RegimeResult` now
  carries `spread_state`, `spread_ratio`, `spread_median`, `macro_trend` and
  `macro_ema`.
- `ValueResult.acceptance`, `directional_bias`, `component_scores` and
  `weights_applied` (F-06); `value.normalized_weights()` validates weights.
- `regime.macro_conflict()` and the `regime.macro_trend_filter` switch.
- Config fields: `regime.spread_baseline_bars`, `regime.spread_baseline_min_samples`,
  `regime.macro_trend_filter`, `location.max_leg_age_bars`.
- Tests: `tests/unit/test_sessions_crypto.py`, `tests/regression/test_regression_phase2_audit.py`
  and new cases in the engine test modules (145 tests in total).

### Changed

- Engine 03 confirms `STRUCTURE_CONFIRMED` only when the current swing pair and
  the last close-confirmed break agree. A confirmed break with a mixed current
  sequence stays `CLOSE_CONFIRMED` and reports
  `STRUCTURE_SEQUENCE_INCOMPLETE`.
- Engine 03 rejects a parent leg that contradicts the last labels and uses the
  nearest opposite swing before the leg end, not the first one in history.
- Engine 04 accepts only `structure.parent_leg`; a missing leg is a block, a
  stale or unconfirmed leg is a block, and an invalidated leg returns inactive
  zones with `entry_eligible = False`.
- Engine 01 classifies `abnormal` from ATR or spread, keeps the two tests
  independent, and always states whether spread data was missing.
- Engine 02 reports `balanced` when price sits inside the value band and flips
  sides repeatedly, instead of reporting a directional acceptance.
- Package version `0.3.0` -> `0.3.1`; `__phase__` notes the remediation.
- `configs/default.yaml`, `docs/formula-specification.md`,
  `docs/engine-interfaces.md`, `docs/state-machines.md`,
  `docs/config-schema.md`, `docs/test-plan.md`, `README.md` and `tests/README.md`.

### Fixed

- Crypto VWAP reset at every weekday gap because BTCUSD used exchange sessions.
- `price_in_zone` counted an invalidation zone as a price zone.
- Historical HH/HL labels could confirm a structure whose current sequence was
  already mixed.
- Engine 04 inferred a Fibonacci leg from bar order and could anchor on a stale
  or unrelated swing pair.
- `abnormal_spread_multiple` was declared but never evaluated; missing spread
  data was silently treated as normal.
- `indicators.ema_trend` was declared but never consumed.
- `parse_symbol_spec` leaked `DataIntegrityError` instead of `ConfigError` for
  an invalid session block.

### Tests

Command: `.venv/Scripts/python -m pytest --cov=src/saridpol_vista/core
--cov=src/saridpol_vista/config --cov=src/saridpol_vista/data
--cov=src/saridpol_vista/store --cov-report=term-missing`

Result (2026-12-12T13:19:43+07:00, Windows, Python 3.11.9):

```
145 passed in 1.80s
core/ coverage: 95% (1241/1304 statements)
all layers coverage: 91%
```

- T01-T06: PASS, including the new audit cases.
- Audit cases: crypto weekday/weekend/midnight/reset boundary, invalidation
  zone never an entry, incomplete current sequence, stale/unknown/future parent
  leg, spread normal/spike/missing/recovery/short baseline, VAS scenarios and
  invalid weights, EMA 200 macro trend.
- T07-T15: **NOT RUN** — engines 06-08, backtest and broker adapters do not
  exist.

### Notes

- No dependency was added, so the SBOM and `docs/license-report.md` are
  unchanged.
- Live execution stays blocked in the configuration loader, by test.
- Formula weights and thresholds remain proposals; no backtest exists.
- PHASE 3 has **not** started. Engines 06-08, the backtest, the dashboard and
  the MT5 adapter need separate approval.

### Fresh clone

Clean clone of `main` at `96829e3` in a temporary folder
(2026-12-12T13:23+07:00, Windows, Python 3.11.9): `git clone` -> venv ->
`pip install -r requirements.txt` -> `pip install -e .` -> `pytest -q` (junit) ->
coverage -> CLI. Result: 145 tests, 0 failures, 0 errors, 0 skipped, 2.47 s;
`core/` 95%; `SARIDPOL VISTA 0.3.1`; `--check-config` reported `config OK`.

### Commit

- Audit remediation commit: `96829e30b5737f7173bef436fdde34473dca0f57`
- Branch: `main`, pushed to `https://github.com/saridpol6-cpu/SARIDPOL-VISTA`
- Remote `main` verified equal to the local commit after the push.

---

## [0.3.0] - 2026-12-12T12:44:51+07:00

PHASE 2 complete — engines 01-05, shared engine models and a working CLI.

### Added

- `src/saridpol_vista/core/models.py` — `Reason`, `TimeframeView`,
  `MarketContext`, `EngineResult`, `SwingPoint`, `StructureEvent`, `Zone`,
  `RegimeEvidence`, result types for engines 01-05, plus `select_view`,
  `usable_bars` (closed and available at the decision time) and
  `input_snapshot_id`.
- `src/saridpol_vista/core/indicators/series.py` — aligned ATR/VWAP/HA series
  helpers and `mean_of`.
- `src/saridpol_vista/core/engines/candle.py` — Engine 05: HA features, body
  and wick ratios, momentum, body change, consecutive direction, persistence.
- `src/saridpol_vista/core/engines/value.py` — Engine 02: session VWAP,
  anchored VWAP, slope, distance in ATR, acceptance/rejection, migration, VAS.
- `src/saridpol_vista/core/engines/structure.py` — Engine 03: swing detection
  with confirmation time, HH/HL/LH/LL, BOS, CHOCH, SWEEP, WICK_BREAK,
  FAILED_BREAK, INVALIDATION, parent structure, state machine, swing noise
  filter.
- `src/saridpol_vista/core/engines/regime.py` — Engine 01: four evidence
  families with configurable weights, trend/range/transition/volatility
  expansion/abnormal classification, minimum agreeing families.
- `src/saridpol_vista/core/engines/location.py` — Engine 04: Fibonacci
  retracement and extension, adaptive pullback zone, structure zone,
  invalidation zone, per-zone invalidation condition.
- `src/saridpol_vista/__main__.py` — working CLI: `--version` and
  `--check-config PATH` (validates and prints the config hash, exit code 2 on
  error).
- `tests/unit/test_engine_candle.py`, `test_engine_value.py`,
  `test_engine_structure.py`, `test_engine_regime.py`,
  `test_engine_location.py`, `test_determinism.py`, `test_cli.py` and
  `tests/regression/test_regression_phase2.py`.

### Changed

- Package version `0.2.0` -> `0.3.0`; `__phase__` reports PHASE 2.
- `pyproject.toml`: version and description.
- `scripts/setup.sh`: installs the package in editable mode so `vista` exists.
- `README.md`: PHASE 2 status, engine list, CLI usage, real test result.
- `docs/roadmap.md`: PHASE 2 marked COMPLETE with its exit criteria.
- `docs/test-plan.md`: T04-T06 marked implemented and passing.
- `docs/engine-interfaces.md`: documents the additive PHASE 2 fields and the
  optional shared indicator argument.
- `docs/dev-environment.md`, `tests/README.md`: current state and records.

### Fixed

- The `vista` console entry point referred to a module that did not exist
  (`saridpol_vista.__main__:main`). The module now exists and both
  `vista --version` and `python -m saridpol_vista --version` were executed.
- Structure swing noise filter compared only with swings of the opposite kind,
  so a chain of swings of one kind escaped the `min_swing_atr` filter. It now
  compares with the last swing that survived the filter (regression covered by
  `test_swing_noise_filter_keeps_significant_swings`).

### Tests

Command: `.venv/Scripts/python -m pytest --cov=src/saridpol_vista/core
--cov=src/saridpol_vista/config --cov=src/saridpol_vista/data
--cov=src/saridpol_vista/store --cov-report=term-missing`

Result (2026-12-12T12:44:51+07:00, Windows, Python 3.11.9):

```
91 passed in 0.42s
core/ coverage: 95.8% (1019/1064 statements)
all layers coverage: 90%
```

- T01-T03: PASS (unchanged from 0.2.0).
- T04 regime: PASS — trend up, trend down, range, volatility expansion,
  abnormal, one-indicator guard, insufficient bars, determinism.
- T05 structure: PASS — swing confirmation time, no swing before confirmation,
  HH/HL, BOS with two closed bars, failed break, wick break, sweep,
  invalidation, noise filter.
- T06 Fibonacci: PASS — up and down leg math, extension math, zone width cap,
  unconfirmed structure, zone invalidation.
- Determinism: PASS — every engine returns equal results on a second call and
  ignores a bar that arrives after the decision time.
- T07-T15: **NOT RUN** — engines 06-08, backtest and broker adapters do not
  exist.
- Fresh clone of the pushed commit `07a1d6f` with
  `pip install -r requirements.txt`, `pip install -e .`, `pytest -q` (junit
  report) and `vista --version`: 91 tests, 0 failures, 0 errors, 0 skipped,
  0.43 s; `core/` coverage 96%; `SARIDPOL VISTA 0.3.0`. Recorded in
  `docs/dev-environment.md`.

### Notes

- Live execution stays blocked in the configuration loader, by test.
- Formula weights and thresholds remain proposals; no backtest exists.
- Heikin-Ashi prices are features only. Engine 05 has no fill-price field.

### Commit

- PHASE 2 feature commit: `07a1d6f915890b77cf1d174bca8f896e566faac1`
- Branch: `main`, pushed to `https://github.com/saridpol6-cpu/SARIDPOL-VISTA`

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
