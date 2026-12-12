# tests/

Automated tests. Plan: `docs/test-plan.md`.

Current state: T01-T03 implemented and passing; T04-T15 are NOT RUN because
those engines do not exist yet.

Layout:

```
tests/
├── conftest.py    deterministic bar factory (no random data)
├── unit/          one function or one module
├── integration/   two or more modules (empty until PHASE 3)
├── regression/    one test per fixed bug
├── e2e/           full pipeline
├── stress/        resource, concurrency, soak
└── fixtures/      synthetic data and golden files
```

Command:

```bash
pytest -q
pytest -q --cov=src/saridpol_vista/core --cov-report=term-missing
```

Rules:

- No random data without a seed.
- No skip in a released test.
- Every fixed bug gets a regression test in the same commit.
