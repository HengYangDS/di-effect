# Design: Resource Catalog Clock Boundary

---

## Context

`run_registry()` is the orchestration boundary for resource catalog generation. It resolves paths,
loads pack specs, collects resource entries, builds registry and lock payloads, and writes or checks
the rendered artifacts. The payload builders already require `generated_at` as an explicit
keyword-only input.

The core runtime owns `Clock` and the stdlib runtime module owns canonical UTC timestamp formatting.
Using those existing contracts removes the local wall-clock decision without adding another resource
catalog abstraction.

## Decision

- Add `clock: Clock | None = None` to `run_registry()`.
- Resolve the active time source with `system_clock() if clock is None else clock`.
- Render the default registry and lock timestamp through
  `format_utc_timestamp(active_clock.utc_now())`.
- Keep check mode as the authority for preserving existing artifact timestamps.
- Inject `FrozenClock` from tests to prove deterministic registry and lock payload construction.

## Boundaries

- The core `Clock` is the runtime time substrate.
- `format_utc_timestamp()` remains the timestamp string-shape authority.
- Resource pack loading, entry collection, registry validation, payload building, and rendering
  remain resource catalog projection logic.
- This slice does not publish events; resource catalog generation has no event consumer contract in
  this change.

## Alternatives Rejected

- Add a resource-catalog timestamp helper. Rejected because the existing `Clock` and UTC formatter
  already define the two real authorities.
- Move time ownership into `build_resource_registry_payload()` or `build_resource_lock_payload()`.
  Rejected because those builders already expose the correct explicit `generated_at` input.
- Migrate every catalog-adjacent report timestamp. Rejected because compliance reports, runtime
  locks, and evidence records have different semantics and need separate proof boundaries.
