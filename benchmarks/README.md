# benchmarks/

Resource benchmark harness for SARIDPOL VISTA.

Plan: `docs/benchmark-plan.md`. **No harness exists yet and no benchmark has
been run.**

Planned entry point (PHASE 4):

```bash
python benchmarks/run_profile.py --profile STANDARD --workload W2 --duration 600
```

Planned outputs (not committed): `benchmarks/results/<profile>-<workload>.json`
and a Markdown report in `research/reports/`.
