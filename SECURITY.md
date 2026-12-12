# SECURITY

## Secret policy

- Secrets live only in `.env` on the local machine, never in Git.
- `.gitignore` blocks `.env`, keys, certificates and local databases.
- `.env.example` holds variable names and placeholder values only.
- Never paste credentials into an issue, chat, log line or error message.

## If a secret reaches a commit

1. Treat the secret as leaked.
2. Rotate or revoke it at the provider immediately.
3. Tell the project owner.
4. Remove the value from the code.
5. Record the incident in `CHANGELOG.md` under Security.

Removing the value from the latest commit is not enough. History keeps it.

## Trading safety

- Live execution is off by default (`VISTA_ALLOW_LIVE_EXECUTION=0`).
- The Risk Supervisor can stop all orders at any time.
- Order submission uses an idempotency key. A timeout triggers a state query,
  not a resend.
- Demo validation is required before any real-money connection.
- No automated order may bypass the Risk Supervisor.

## Dependencies

- Dependencies are pinned by range in `requirements.txt`.
- A dependency license audit is in `docs/license-report.md`.
- Do not add a package that is unmaintained, unlicensed or has a copyleft
  license without written owner approval.

## Reporting a vulnerability

Report privately to the repository owner `saridpol6-cpu`. Do not open a public
issue. State the affected version, the impact and the steps to reproduce.

## Status

PHASE 2 is complete: engines 01-05, the configuration loader, the bar store and
the `vista` CLI exist and run offline. There is no network listener, no broker
connection and no order path yet, so the runtime attack surface stays local.
Live and real-money execution stay blocked in the configuration loader, by
test. The dependency inventory is in `sbom/` and is regenerated when
`requirements.txt` changes.
