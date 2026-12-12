# Development Environment and Portability

Version 1.0 — 2026-12-12T12:00:19+07:00.

## 1. Tested environment

| Item | Value |
|---|---|
| OS | Windows (win32), Git Bash terminal |
| Python | 3.11.9 |
| Git | 2.56.0.windows.2 |
| Project root | local folder, not fixed in any committed file |
| Record time source | system clock, UTC, converted to Asia/Bangkok (+07:00) |
| SBOM tool | `cyclonedx-bom` 9.0.2 (`cyclonedx-py`), CycloneDX spec 1.6 |
| License tool | `pip-licenses` 5.5.5 |

Note: Git Bash on Windows did not apply `TZ=Asia/Bangkok` to `date`. Convert
UTC to Bangkok time by adding 7 hours, or use PowerShell
`(Get-Date).ToUniversalTime().AddHours(7)`.

## 2. Fresh clone procedure

```bash
git clone https://github.com/saridpol6-cpu/SARIDPOL-VISTA.git
cd SARIDPOL-VISTA
git log --oneline -5
python -m venv .venv
source .venv/Scripts/activate     # Windows Git Bash
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .                   # needed for the vista entry point
cp .env.example .env
pytest -q
vista --version
```

## 3. OS notes

### Windows
- Use Git Bash for the commands above.
- Activate with `.venv/Scripts/activate`.
- MT5 (PHASE 6) needs the MetaTrader 5 terminal installed and running.
- Paths in config use forward slashes.

### Linux / macOS
- Activate with `.venv/bin/activate`.
- MT5 adapter is unavailable. Backtest and paper mode work.

## 4. Data preparation

Historical data is not in Git. Put files in the folder from `.env`
(`VISTA_DATA_DIR`, default `./data/history`). See `research/README.md` for the
expected file format.

## 5. Portability rules

- No absolute path in any committed file.
- No local file referenced by name in documentation.
- Secrets only in `.env`.
- Any new dependency goes into `requirements.txt` and `pyproject.toml` in the
  same commit.

## 6. Fresh-clone test record

| Date | Machine | Steps done | Result |
|---|---|---|---|
| 2026-12-12T12:07+07:00 | Windows, Python 3.11.9 | `bash scripts/setup.sh` in an empty folder: venv created, `pip install -r requirements.txt` succeeded, `.env` created | PASS (install only; PHASE 1 had no code) |
| 2026-12-12T12:26+07:00 | Windows, Python 3.11.9, project folder | `pytest -q`, coverage on `core/` | PASS: 41 passed in 0.97s, `core/` 94.7% |
| 2026-12-12T12:29+07:00 | Windows, Python 3.11.9, clean clone of `main` at `11f1cf5` in a temporary folder | `git clone` -> `python -m venv .venv` -> `pip install -r requirements.txt` -> `pytest -q` -> coverage on `core/` | PASS: 41 passed in 0.82s, `core/` 95% |
| 2026-12-12T12:44+07:00 | Windows, Python 3.11.9, project folder | `pytest -q`, coverage, `vista --version`, `vista --check-config` | PASS: 91 tests (junit: 0 failures, 0 errors, 0 skipped), `core/` 95.8% |
| 2026-12-12T12:47+07:00 | Windows, Python 3.11.9, clean clone of `main` at `07a1d6f` in a temporary folder | `git clone` -> venv -> `pip install -r requirements.txt` -> `pip install -e .` -> `pytest -q` (junit) -> coverage -> `vista --version` | PASS: 91 tests, 0 failures, 0 errors, 0 skipped, 0.43 s; `core/` 96%; `SARIDPOL VISTA 0.3.0` |
| 2026-12-12T13:19+07:00 | Windows, Python 3.11.9, project folder | `pytest -q`, coverage on all layers and on `core/`, `vista --version`, `vista --check-config` | PASS: 145 tests (junit: 0 failures, 0 errors, 0 skipped), `core/` 95% (1241/1304), all layers 91%, `SARIDPOL VISTA 0.3.1` |
| 2026-12-12T13:23+07:00 | Windows, Python 3.11.9, clean clone of `main` at `96829e3` in a temporary folder | `git clone` -> venv -> `pip install -r requirements.txt` -> `pip install -e .` -> `pytest -q` (junit) -> coverage -> `--version` -> `--check-config` | PASS: 145 tests, 0 failures, 0 errors, 0 skipped, 2.47 s; `core/` 95%; `SARIDPOL VISTA 0.3.1`; `config OK` |
| 2026-12-12T14:03+07:00 | Windows, Python 3.11.9, clean clone of `main` at `233e7b7` in a temporary folder | `git clone` -> venv -> `pip install -r requirements.txt` -> `pip install -e .` -> `pytest` (junit) -> coverage on all layers -> `--version` -> `--check-config` -> check that `sbom/` and the workflow arrived | PASS: 145 tests, 0 failures, 0 errors, 0 skipped, 2.57 s; total coverage 91% (1853 statements, 170 missed); `SARIDPOL VISTA 0.3.1`; `config OK`; `sbom/` has 2 files; `.github/workflows/ci.yml` present; every step exit code 0 |
| 2026-12-12T16:17+07:00 | Windows, Python 3.11.9, Git 2.56.1.windows.1, clean clone of `main` at `c47cd1def69a5469a4534426d72fb8ca81b9531e` in a temporary folder | `git clone` -> venv -> `pip install -r requirements.txt` -> `pip install -e .` -> `pytest` with coverage on all layers -> `--version` -> `--check-config` -> `scripts/sanitize_sbom.py --check` | PASS: 150 tests, 0 failures, 0 errors, 0 skipped, 2.67 s; total coverage 91% (1853 statements, 170 missed); `SARIDPOL VISTA 0.3.1`; `config OK`; both SBOM files free of forbidden local paths; every step exit code 0 |
| 2026-12-12T16:24+07:00 | Windows, Python 3.11.9, working tree at docs checkpoint `22aad8938c619bbb780ee2b768b131ba4cb8b05b` (R03 docs finalization) | `scripts/sanitize_sbom.py --check` -> `pytest` -> `--version` -> `--check-config` -> SBOM secret/path scan | PASS: 150 passed in 0.72 s; sanitizer exit 0; CLI exit 0; SBOM files clean. Clean clone not re-run (docs-only since `c47cd1d`). GitHub Actions CI run `48956967949` on `22aad89`: `completed` / `success`. |
| 2026-12-12T16:25+07:00 | GitHub Actions (`ubuntu-latest`, Python 3.11) on docs-only commit `de06b442f71d4c46bc708a6378605d646c871cf5` (R03) | CI run `48957544765` (checkout, install, pytest + coverage, CLI smoke, artifact upload) | `completed` / `success` (all 11 steps succeeded, finished `2026-12-12T16:25:37+07:00`). Clean clone not re-run (docs-only). |
| 2026-12-12T16:32+07:00 | R04 Final Documentation Audit (docs-only, parent `de06b442f71d4c46bc708a6378605d646c871cf5`) | Remote/CI audit (`48956842212`, `48956967949`, `48957544765`), `git diff -- src/`, doc diff & secret checks | Docs aligned with verified GitHub state. Clean clone not re-run (docs-only since `c47cd1d`). |

The first clean clone failed with `ModuleNotFoundError: No module named
'saridpol_vista.data'` because `.gitignore` hid the data package. Commit
`11f1cf5` fixed the rule and the second clean clone passed. The clean clones at
`07a1d6f`, `96829e3` and `233e7b7` passed with the CLI installed. The clone at
`233e7b7` also proves that the SBOM files and the CI workflow are in the
repository. Engine tests T07-T15 remain NOT RUN; PHASE 3 has not started.

## 7. CI and supply chain checks

### 7.1 GitHub Actions CI

`.github/workflows/ci.yml` runs on every push to `main`, on every pull request
and on manual dispatch. One job, Python 3.11, `contents: read` permission only:

1. `actions/checkout@v4`
2. `actions/setup-python@v5` with pip cache
3. `pip install -r requirements.txt`
4. `pip install -e .`
5. `pytest` with JUnit XML and coverage on `core/`, `config/`, `data/`, `store/`
6. `vista --version` and `vista --check-config configs/default.yaml`
7. upload the JUnit report as a build artifact (7 days)

The workflow file is not evidence of a passing build. The run id, the commit it
ran on and the conclusion are recorded in `CHANGELOG.md` after the push, and
can be re-checked with:

```bash
gh run list --repo saridpol6-cpu/SARIDPOL-VISTA --limit 5
gh run view <run-id> --repo saridpol6-cpu/SARIDPOL-VISTA
```

First run after the workflow was added: `48944783128` on commit `233e7b7`,
conclusion success, all 8 steps success
(https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48944783128).
Cleanup R02 implementation run: `48956842212` on commit `c47cd1d`, conclusion
success
(https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48956842212).
Previous R02 docs checkpoint run: `48956967949` on commit `22aad89`, conclusion
success
(https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48956967949).
R03 docs finalization run: `48957544765` on commit `de06b442`, conclusion
success
(https://github.com/saridpol6-cpu/SARIDPOL-VISTA/actions/runs/48957544765).
`main` has no branch protection yet; the recommended settings are reported to
the owner and are not applied without approval.

### 7.2 SBOM and license inventory

Both files in `sbom/` are generated, never written by hand. Full procedure and
limitations: `docs/license-report.md` section 3.1. Short form, with the package
installed in the active environment:

```bash
pip install cyclonedx-bom pip-licenses
cyclonedx-py environment --pyproject pyproject.toml --spec-version 1.6 \
  --output-format JSON --output-file sbom/saridpol-vista.cdx.json
pip-licenses --format=json --with-urls --with-license-file --with-notice-file \
  > sbom/dependency-licenses.json
python scripts/sanitize_sbom.py
python scripts/sanitize_sbom.py --check
```

Regenerate and sanitize them in the same commit as any dependency change.
`tests/unit/test_supply_chain.py` enforces this check in pytest and CI.

### 7.3 Pre-commit checks

```bash
git diff --check          # whitespace and conflict markers
git status --short        # only intended files
grep -rInE 'gho_|ghp_|sk-[A-Za-z0-9]{10,}' --include='*.md' --include='*.py' .
```

The last command is a fast secret check. It never prints a full secret: report
the file and the kind of value only.

## 8. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `git: not a repository` | wrong folder | `cd` to the project root |
| `ModuleNotFoundError` | venv not active | activate the venv |
| `TZ` shows +0000 | Git Bash on Windows ignores TZ | convert UTC + 7 hours |
| Push rejected (auth) | credentials missing | configure a GitHub token, retry |
| Push rejected (non-fast-forward) | remote is ahead | `git pull --rebase`, resolve, retry |
