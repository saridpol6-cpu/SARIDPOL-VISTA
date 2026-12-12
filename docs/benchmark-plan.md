# Resource Benchmark Plan

Version 1.0 — 2026-12-12T12:00:19+07:00 — PHASE 1 plan. **No benchmark has been
run.** Every number below is a design target.

## 1. Profiles

| Profile | vCPU | RAM | Purpose |
|---|---|---|---|
| LOW | 1 | 1 GB | small VPS, 24/7 monitoring |
| STANDARD | 2 | 4 GB | default development machine |
| HIGH | 4 | 8 GB | heavy backtest and Monte Carlo |

## 2. Targets

| Metric | Idle | Normal load | Peak |
|---|---|---|---|
| Working set RAM | <= 150 MB | <= 350 MB | <= 500 MB |
| CPU average (1 vCPU) | <= 3% | <= 30% | <= 80% short burst |
| Memory growth after warm-up | — | <= 5% per hour | — |
| Startup time | <= 3 s | — | — |
| Bar event latency P95 | — | <= 20 ms | <= 50 ms |
| Bar event latency P99 | — | <= 50 ms | <= 120 ms |

## 3. Workloads

| ID | Workload | Detail |
|---|---|---|
| W1 | Idle | connected, waiting for bars, dashboard off |
| W2 | Normal | M1 bars for one symbol, all engines on, SQLite writes |
| W3 | Burst | 10k bars fed as fast as possible, bounded queue |
| W4 | Backtest | 1 year M5, walk-forward 4 windows |
| W5 | Monte Carlo | 1000 resamples, seeded |
| W6 | Soak | 24 h simulated run at normal load |

## 4. Metrics to collect

CPU average and peak; RAM working set, private bytes, peak memory; memory
growth over time; thread count; handle count; disk read/write; startup time;
event processing latency P50/P95/P99; database size growth; log volume.

Tool: `psutil` sampled every second, plus a monotonic timer around the bar
handler. Output: JSON plus a Markdown report.

## 5. Measurement protocol

1. Clean start: new process, empty caches, no other heavy task.
2. Warm-up: discard the first 60 s (or the first 1000 bars).
3. Measure: at least 10 minutes for W1-W3, full run for W4-W6.
4. Repeat 3 times. Report the median and the worst run.
5. Record: OS build, CPU model, RAM, Python version, config hash, commit hash.
6. Never compare runs with different config hashes or commit hashes.

## 6. Engineering rules to verify

- bounded historical bars (`data.max_bars_in_memory`)
- incremental indicator updates; no full recompute per bar
- event-driven pipeline; no polling loop faster than 1 Hz
- bounded queues with a drop-with-warning policy
- log volume limit with rotation
- minimal caching; no unbounded dict
- graceful shutdown: database closed, threads joined

## 7. Report template

```markdown
# Benchmark Report <version> - <ISO 8601 +07:00>

Profile: STANDARD (2 vCPU, 4 GB)
Machine: <CPU model>, <RAM>, <OS build>
Python: 3.11.x
Commit: <hash>
Config hash: <sha256>
Workload: W2, duration 600 s, 3 runs

| Metric | Run 1 | Run 2 | Run 3 | Median | Target | Pass |
|---|---|---|---|---|---|---|
| CPU avg % | | | | | <= 30 | |
| RAM working set MB | | | | | <= 350 | |
| Peak RAM MB | | | | | <= 500 | |
| Growth %/h | | | | | <= 5 | |
| Latency P95 ms | | | | | <= 20 | |
| Latency P99 ms | | | | | <= 50 | |

Result: PASS / FAIL
Notes: <what failed and why>
```

## 8. Status

| Workload | Script | Run | Result |
|---|---|---|---|
| W1-W6 | not written | 0 | NOT RUN |

Planned harness: `benchmarks/run_profile.py --profile <LOW|STANDARD|HIGH>
--workload <W1..W6>`, delivered in PHASE 4.
