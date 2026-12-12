# tests/

Automated tests. Plan: `docs/test-plan.md`. **No test exists yet.**
PHASE 1 test status: NOT RUN.

Planned layout:

```
tests/
├── unit/          one function or one engine
├── integration/   two or more modules
├── regression/    one test per fixed bug
├── e2e/           full pipeline
├── stress/        resource, concurrency, soak
└── fixtures/      synthetic data and golden files
```

Command: `pytest -q`
