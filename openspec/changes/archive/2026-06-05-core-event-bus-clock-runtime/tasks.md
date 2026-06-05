# Tasks: Core Event Bus Clock Runtime

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-06

---

## Change Preparation

- [x] 0.1 Confirm existing event envelope, hook manager, core effect, and governance kernel shapes.
- [x] 0.2 Create OpenSpec change `core-event-bus-clock-runtime`.

## Implementation

- [x] 1.1 Add core `Clock`, `SystemClock`, and `FrozenClock` runtime capability.
- [x] 1.2 Add core `EventBus`, `NoopEventBus`, and `HookEventBus`.
- [x] 1.3 Inject `event_bus` and `clock` into governance planning effects.
- [x] 1.4 Add deterministic event/clock tests for core and governance.

## Validation

- [x] 2.1 Run focused unit tests, formatting/lint/type checks, OpenSpec checks, and task closeout.
