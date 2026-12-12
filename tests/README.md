# tests/

Automated tests. Plan: `docs/test-plan.md`.

Current state: T01-T06 implemented and passing, plus the PHASE 2 audit suite
(145 tests). T07-T15 are NOT RUN because Engines 06-08 and the backtest do not
exist yet.

Audit suites: `unit/test_sessions_crypto.py` (crypto 24/7 sessions),
`regression/test_regression_phase2_audit.py` (config validation, no look-ahead,
determinism) and new cases inside the engine test modules for F-02 to F-06 and
EMA 200.

Layout:

```
tests/
├── conftest.py    deterministic fixtures: bars, closes, market context, config
├── unit/          one function, one module or one engine
├── regression/    one test per fixed bug, never deleted
├── integration/   two or more modules (empty until PHASE 3)
├── e2e/           full pipeline (empty)
├── stress/        resource, concurrency, soak (empty)
└── fixtures/      synthetic data and golden files
```

Commands:

```bash
pytest -q
pytest -q --cov=src/saridpol_vista/core --cov-report=term-missing
```

Rules:

- No random data without a seed.
- No skip in a released test.
- Every fixed bug gets a regression test in the same commit.
- Positive and negative cases for every trigger and every engine gate.
