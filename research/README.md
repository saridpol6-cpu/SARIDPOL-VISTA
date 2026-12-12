# research/

Research notes, data procedures and (from PHASE 4) backtest reports.

## Data policy

- Historical and tick data are **not** stored in this repository.
- Put data in the folder set by `VISTA_DATA_DIR` (default `./data/history`).
- `data/` and common data formats are ignored by `.gitignore`.
- Do not publish provider data. Check your provider's terms first.

## Expected file format (proposed for PHASE 2 loader)

CSV, one file per symbol and timeframe:

```
data/history/BTCUSD_M5.csv
```

Columns:

```
time,open,high,low,close,volume
2024-01-02T00:00:00Z,44100.0,44180.5,44090.0,44150.2,132.4
```

Rules:

- `time` is the bar **open** time in UTC, ISO 8601 with `Z`.
- Rows are sorted by time and have no duplicate timestamp.
- `high >= max(open, close)` and `low <= min(open, close)`.
- Missing bars are detected, not filled silently.

## Loader rules

1. Validate every row (`DataIntegrityError` on failure).
2. Compute `close_time` from the timeframe and `available_time` from the feed.
3. Never use a bar before its `available_time`.

## Folders (planned)

```
research/
├── README.md
├── notes/        design experiments and decisions
└── reports/      backtest and benchmark reports (PHASE 4)
```

Reports are added only with real run output. Planned experiments that have not
been run are labelled `PROPOSAL`, never `RESULT`.
