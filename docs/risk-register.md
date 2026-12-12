# Risk Register

Version 1.0 — 2026-12-12T12:00:19+07:00.

Severity: 1 low, 2 medium, 3 high, 4 critical.
Likelihood: 1 rare, 2 possible, 3 likely.

| ID | Risk | Severity | Likelihood | Impact | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|---|
| R-01 | Real money lost by a bug or bad config | 4 | 2 | Capital loss | live off by default; risk gate mandatory; demo validation; kill switch | owner | Open |
| R-02 | Look-ahead bias makes backtest results unreal | 4 | 3 | False confidence | closed-bar rule, `available_time` gate, look-ahead tests T02/T12 | dev | Open |
| R-03 | Duplicate order after a timeout | 4 | 2 | Double exposure | idempotency key, state query on timeout, test T10 | dev | Open |
| R-04 | Overfitting on in-sample data | 3 | 3 | Strategy fails live | walk-forward, out-of-sample holdout, parameter sensitivity | dev | Open |
| R-05 | Secret committed to Git | 4 | 2 | Account compromise | `.gitignore`, `.env` only, rotation policy, review before commit | owner | Open |
| R-06 | Memory growth over long run | 3 | 3 | Crash or restart | bounded bars, bounded queues, soak test T15 | dev | Open |
| R-07 | Broker API behaviour differs from assumptions | 3 | 3 | Order errors | adapter isolation, demo validation, reconciliation | dev | Open |
| R-08 | Resource targets not met on LOW profile | 2 | 3 | Cannot run on a VPS | benchmark each phase, incremental computation | dev | Open |
| R-09 | Data gaps or bad ticks corrupt indicators | 3 | 3 | Wrong signals | validator, gap rejection, `DataIntegrityError` | dev | Open |
| R-10 | Scope creep adds frameworks and bloat | 2 | 3 | Slow delivery | fixed stack list, CHANGELOG reason required | owner | Open |
| R-11 | License conflict with a dependency | 2 | 1 | Legal problem | license audit, no copyleft without approval | owner | Open |
| R-12 | Data provider terms violated by backtest use | 2 | 2 | Access revoked | confirm provider terms before PHASE 2 data use | owner | Open |
| R-13 | Originality challenge from another vendor | 2 | 1 | Reputational and legal | original implementation, NOTICE, no copied code | owner | Open |
| R-14 | Unverified claims in reports (test or performance) | 3 | 3 | Lost trust | report format requires real output; `NOT RUN` rule | dev | Open |
| R-15 | Push failure blocks cross-machine work | 2 | 2 | Work stranded | commit locally, report pending push, retry with auth | dev | Open |
| R-16 | Single machine dependency (local-only files) | 2 | 2 | Not portable | no absolute paths, fresh-clone test | dev | Open |
| R-17 | Clock and timezone error in records | 2 | 2 | Wrong audit trail | timestamps from system clock, converted to +07:00 | dev | Open |
| R-18 | Heikin-Ashi price used as fill price | 3 | 1 | Wrong P&L in backtest | rule INV-08, static check, test T02 | dev | Open |
| R-19 | Regime flapping causes overtrading | 2 | 3 | Cost drag | hysteresis, confirmation bars, transition state | dev | Open |
| R-20 | Broker terms forbid algorithmic trading | 3 | 1 | Account closed | check terms before PHASE 6 | owner | Open |

## Review rule

This register is reviewed at the end of every phase. A risk closes only with
evidence in `CHANGELOG.md` (test, benchmark or document). Severity 4 risks are
reported in every development report.
