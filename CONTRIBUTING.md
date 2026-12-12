# CONTRIBUTING

## Workflow

1. Pull the latest `main` before you start work.
2. Create a branch: `feature/<name>` or `fix/<name>`.
3. Make a small, focused change.
4. Run the tests that cover your change and record the real output.
5. Update `README.md` and `CHANGELOG.md`.
6. Commit with a clear message.
7. Push and report the commit hash.

Commit message prefixes: `feat:`, `fix:`, `test:`, `docs:`, `perf:`, `refactor:`,
`chore:`.

Examples:
- `feat: add market regime classifier`
- `fix: prevent duplicate order submission`
- `test: add VWAP calculation regression tests`

## Code rules

- Python 3.11, type hints on public functions, docstrings on modules.
- No broker SDK import inside the Core Domain.
- No network call inside a pure calculation function.
- No wall clock or random value inside engine logic; pass them in.
- Every fixed bug gets a regression test in the same commit.
- Keep functions small and pure where possible.

## Document rules

- Write facts. Never write that a test passed unless you ran it.
- Use ISO 8601 with `+07:00` for times.
- Update the document that the change affects, in the same commit.

## Do not commit

- `.env`, keys, passwords, broker logins, account IDs.
- Large data files, databases, logs, caches.
- Generated reports unless the project owner asks for them.

## Review checklist

- [ ] Tests run, result recorded honestly
- [ ] README status matches the code
- [ ] CHANGELOG entry with timestamp
- [ ] No secret in the diff
- [ ] Change is in scope
