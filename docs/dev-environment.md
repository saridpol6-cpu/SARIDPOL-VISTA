# Development Environment and Portability

Version 1.0 — 2026-12-12T12:00:19+07:00.

## 1. Tested environment (PHASE 1 documentation work)

| Item | Value |
|---|---|
| OS | Windows (win32), Git Bash terminal |
| Python | 3.11.9 |
| Git | 2.56.0.windows.2 |
| Project root | local folder, not fixed in any committed file |
| Record time source | system clock, UTC, converted to Asia/Bangkok (+07:00) |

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
cp .env.example .env
pytest -q                          # PHASE 1: no tests yet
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
| 2026-12-12T12:07+07:00 | Windows, Python 3.11.9 | `bash scripts/setup.sh` in an empty folder: venv created, `pip install -r requirements.txt` succeeded, `.env` created | PASS (install only; no application or tests exist yet) |
| — | clean machine clone | full clone -> install -> test -> run | **NOT RUN** |

The fresh-clone test is required before PHASE 2 is declared complete. It has
not been run because PHASE 1 has no installable code.

## 7. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `git: not a repository` | wrong folder | `cd` to the project root |
| `ModuleNotFoundError` | venv not active | activate the venv |
| `TZ` shows +0000 | Git Bash on Windows ignores TZ | convert UTC + 7 hours |
| Push rejected (auth) | credentials missing | configure a GitHub token, retry |
| Push rejected (non-fast-forward) | remote is ahead | `git pull --rebase`, resolve, retry |
