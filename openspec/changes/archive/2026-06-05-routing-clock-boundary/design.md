# Design: Routing Clock Boundary

---

## Context

`routing.signals._run()` and `profile_repair_plan._run()` are terminal CLI shells. They resolve the
repo root, optionally re-exec into the host environment, call projection helpers, write artifacts,
and emit a short status line. The only runtime time decision in those paths is the `generated_at`
field placed into the JSON payload.

The core runtime already provides `Clock` plus `system_clock()`, and the stdlib runtime module
already owns canonical UTC timestamp formatting. Reusing those contracts keeps the CLI shell thin
without adding another timestamp facade.

## Decision

- Add `clock: Clock | None = None` to both private `_run()` functions.
- Resolve the active time source with `system_clock() if clock is None else clock`.
- Render `generated_at` through `format_utc_timestamp(active_clock.utc_now())`.
- Inject `FrozenClock` from tests to prove deterministic payload generation.

## Boundaries

- The core `Clock` is the runtime time substrate.
- `format_utc_timestamp()` remains the string-shape authority.
- Routing snapshot construction, profile-repair planning, and Markdown rendering remain derived
  projection helpers and do not own runtime time.
- The CLIs do not publish lifecycle events in this slice; introducing event publication would be a
  separate semantic decision with a consumer and envelope contract.

## Alternatives Rejected

- Add an OpenSpec-specific report timestamp helper. Rejected because this would add a small wrapper
  around two existing authorities (`Clock` and UTC formatting) without removing meaningful
  complexity.
- Change payload timestamps to `datetime.isoformat()`. Rejected because this slice only changes time
  ownership; consumers already rely on the canonical `Z` shape.
- Migrate every `generated_at` call in repo tooling. Rejected because report generation, locking,
  Chronicle envelopes, telemetry, and runtime records have different semantics and need separate
  proof boundaries.
