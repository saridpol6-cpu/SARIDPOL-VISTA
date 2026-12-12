# State Machine Definitions

Version 1.0 — 2026-12-12T12:00:19+07:00 — PHASE 1 design. Not implemented.

All transitions record `from_state`, `to_state`, `event_time`,
`confirmation_time`, `reason_codes` and `setup_id`.

---

## 1. Setup lifecycle

```mermaid
stateDiagram-v2
    [*] --> MARKET_SCANNING
    MARKET_SCANNING --> REGIME_IDENTIFIED: regime valid
    REGIME_IDENTIFIED --> BIAS_ESTABLISHED: bias agrees with regime
    BIAS_ESTABLISHED --> STRUCTURE_CONFIRMED: structure confirmed on close
    STRUCTURE_CONFIRMED --> LOCATION_VALIDATED: valid zone with invalidation
    LOCATION_VALIDATED --> ENTRY_TRIGGERED: trigger fires
    ENTRY_TRIGGERED --> RISK_APPROVED: risk gate approves
    RISK_APPROVED --> ORDER_SUBMITTED: order sent with idempotency key
    ORDER_SUBMITTED --> POSITION_ACTIVE: fill confirmed
    POSITION_ACTIVE --> POSITION_MANAGED: management applies
    POSITION_MANAGED --> POSITION_CLOSED: exit or stop or target
    POSITION_CLOSED --> [*]

    MARKET_SCANNING --> WAIT: incomplete evidence
    REGIME_IDENTIFIED --> WAIT: bias unclear
    BIAS_ESTABLISHED --> WAIT: structure unconfirmed
    LOCATION_VALIDATED --> NO_TRADE: no valid location or R:R fails
    ENTRY_TRIGGERED --> REJECTED_BY_RISK: risk gate refuses
    RISK_APPROVED --> EXECUTION_FAILED: broker error or timeout
    ORDER_SUBMITTED --> EXECUTION_FAILED: rejection
    WAIT --> MARKET_SCANNING: next bar
    NO_TRADE --> MARKET_SCANNING: next bar
    STRUCTURE_CONFIRMED --> INVALIDATED: invalidation rule hit
    LOCATION_VALIDATED --> EXPIRED: time limit reached
    ENTRY_TRIGGERED --> EXPIRED: trigger too old
    POSITION_ACTIVE --> POSITION_CLOSED: emergency stop
```

Transition table:

| From | Event | To | Guard |
|---|---|---|---|
| `MARKET_SCANNING` | regime evaluated | `REGIME_IDENTIFIED` | `regime.valid` and not `abnormal` |
| `REGIME_IDENTIFIED` | bias computed | `BIAS_ESTABLISHED` | bias and regime agree |
| `BIAS_ESTABLISHED` | structure result | `STRUCTURE_CONFIRMED` | close confirmation, not wick |
| `STRUCTURE_CONFIRMED` | location result | `LOCATION_VALIDATED` | active zone plus invalidation rule |
| `LOCATION_VALIDATED` | trigger evaluation | `ENTRY_TRIGGERED` | trigger hit on closed bar |
| `ENTRY_TRIGGERED` | risk check | `RISK_APPROVED` | all checks pass |
| `RISK_APPROVED` | order send | `ORDER_SUBMITTED` | idempotency key stored |
| `ORDER_SUBMITTED` | fill event | `POSITION_ACTIVE` | broker fill greater than 0 |
| `POSITION_ACTIVE` | management | `POSITION_MANAGED` | plan exists |
| `POSITION_MANAGED` | exit | `POSITION_CLOSED` | exit condition met |
| any pre-order state | invalidation | `INVALIDATED` | invalidation rule true |
| any pre-order state | timeout | `EXPIRED` | `setup_ttl_bars` passed |
| `ENTRY_TRIGGERED` | risk refuse | `REJECTED_BY_RISK` | first failed check |

Rules:

- No state skips. A setup cannot go from `BIAS_ESTABLISHED` to
  `ENTRY_TRIGGERED` without structure and location.
- Terminal states: `POSITION_CLOSED`, `INVALIDATED`, `EXPIRED`,
  `REJECTED_BY_RISK`, `EXECUTION_FAILED`, `NO_TRADE`.
- `WAIT` is not terminal. It returns to scanning on the next bar.
- Every setup id is unique and immutable.

---

## 2. Structure lifecycle (Engine 03)

```
UNCONFIRMED -> VALUE_TRANSITION -> CLOSE_CONFIRMED -> STRUCTURE_CONFIRMED
-> LOCATION_READY -> INVALIDATED
```

| State | Meaning | Entry condition |
|---|---|---|
| `UNCONFIRMED` | a level is broken only by a wick | wick beyond level, close inside |
| `VALUE_TRANSITION` | price closes across the level, acceptance not proven | close beyond level |
| `CLOSE_CONFIRMED` | a second closed bar holds beyond the level | `confirm_bars` closed beyond |
| `STRUCTURE_CONFIRMED` | swing sequence updated and swing IDs assigned | HH/HL or LH/LL complete |
| `LOCATION_READY` | zones built from this structure are valid | Engine 04 returned active zones |
| `INVALIDATED` | price closed through the invalidation level | invalidation rule true |

Notes:

- `WICK_BREAK` and `CLOSE_CONFIRMED` are separate events. They must never be
  merged.
- Maximum backtrack: `max_backtrack_bars` (default 200). Older structures are
  archived, not deleted.

### 2.1 Confirmation integrity (audit F-03)

`STRUCTURE_CONFIRMED` needs both conditions on the latest closed bar:

1. a close-confirmed `BOS` or `CHOCH` exists, and
2. its `direction` equals the direction of the current parent impulse leg, and
3. that leg exists and does not contradict the last labels.

Older `HH`/`HL` labels in the swing list are **not** evidence. A break whose
current swing pair is mixed stays `CLOSE_CONFIRMED` and reports
`STRUCTURE_SEQUENCE_INCOMPLETE` with severity `warn`.

Every `BOS`, `CHOCH`, `SWEEP`, `WICK_BREAK`, `FAILED_BREAK` and `INVALIDATION`
event carries:

- `parent_structure_id`: the `LEG-<start>-<end>` id of the structure it belongs to;
- `swing_id`: the swing whose level was broken or invalidated.

### 2.2 Parent impulse leg (audit F-04)

`StructureResult.parent_leg` is the only Fibonacci anchor Engine 04 accepts.
The leg is built from the newest swing and the nearest opposite swing before it
(i.e. the impulse that the newest swing completed). A leg that a close has
traded beyond its origin is `valid = False` with `invalidated_at` set. An old
leg is never reused after a swing replacement: the new swing becomes the leg end
and the leg id changes.

---

## 3. Position lifecycle (Engine 07 with Engine 08)

```mermaid
stateDiagram-v2
    [*] --> PENDING_SUBMIT
    PENDING_SUBMIT --> SUBMITTED: accepted by broker
    PENDING_SUBMIT --> FAILED: error before send
    SUBMITTED --> OPEN: fill
    SUBMITTED --> FAILED: rejection or timeout
    OPEN --> BREAKEVEN_SET: move stop to entry
    OPEN --> PARTIALLY_CLOSED: partial take
    PARTIALLY_CLOSED --> OPEN: remainder held
    BREAKEVEN_SET --> TRAILING: trail active
    OPEN --> TRAILING: trail active
    TRAILING --> CLOSED: stop or target
    OPEN --> CLOSED: stop, target, time exit, structure exit
    PARTIALLY_CLOSED --> CLOSED: remainder exit
    FAILED --> [*]
    CLOSED --> [*]
```

Rules:

- Stop loss exists before the order leaves the system. An order without a stop
  is rejected.
- `move_stop` only reduces risk. A stop is never moved away from price.
- On `EXECUTION_FAILED` with an unknown broker state, the system queries the
  broker before it sends anything else.
- Emergency stop closes or protects every position and blocks new entries.

---

## 4. Risk gate decision

```mermaid
stateDiagram-v2
    [*] --> CHECKING
    CHECKING --> APPROVED: all checks pass
    CHECKING --> REJECTED: first check fails
    CHECKING --> HALTED: emergency stop active
    APPROVED --> [*]
    REJECTED --> [*]
    HALTED --> [*]
```

Check order, and the reason code for each failure:

1. `RISK_EMERGENCY_STOP`
2. `RISK_DUPLICATE_ORDER`
3. `MARKET_SESSION_CLOSED`
4. `SPREAD_TOO_WIDE`
5. `RISK_PER_TRADE_EXCEEDED`
6. `DAILY_LOSS_LIMIT`
7. `DAILY_DRAWDOWN_LIMIT`
8. `MAX_DRAWDOWN_LIMIT`
9. `MAX_OPEN_POSITIONS`
10. `AGGREGATE_EXPOSURE_LIMIT`
11. `CORRELATED_EXPOSURE_LIMIT`
12. `PORTFOLIO_RISK_LIMIT`

---

## 5. System health states

```mermaid
stateDiagram-v2
    [*] --> STARTING
    STARTING --> RECONCILING: config loaded
    RECONCILING --> READY: broker state matches local state
    RECONCILING --> DEGRADED: broker unreachable or mismatch
    READY --> DEGRADED: connection lost
    DEGRADED --> RECONCILING: reconnect
    READY --> SHUTTING_DOWN: stop request
    DEGRADED --> SHUTTING_DOWN: stop request
    SHUTTING_DOWN --> [*]
```

- `READY`: new entries allowed, subject to the risk gate.
- `DEGRADED`: no new entries. Existing positions rely on broker-side stops.
- `SHUTTING_DOWN`: flush queues, close the database cleanly, cancel pending
  timers.

---

## 6. Entry mode separation

Mode is stored on the setup at creation and never changed.

| Mode | State prefix | Statistics bucket |
|---|---|---|
| A proactive | `A_` | `stats.proactive` |
| B confirmed | `B_` | `stats.confirmed` |

A report that mixes both modes must show the split as well as the total.
