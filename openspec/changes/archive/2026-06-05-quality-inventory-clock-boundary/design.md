# Design: Quality Inventory Clock Boundary

---

## Context

Quality-tool inventory generation has two distinct responsibilities:

- the CLI orchestrates cache handling, option binding, artifact write/check mode, and user-facing
  status output;
- runtime artifact helpers collect inventory components, shape the payload, render Markdown, and
  build artifact projections.

The payload builder performs the wall-clock read while shaping the payload. That makes the
projection helper both a payload constructor and a runtime time source.

## Decision

- Add `generated_at_utc: str` as a keyword-only input to `build_quality_tool_inventory_payload()`.
- Add `clock: Clock | None = None` to the private CLI `_run()` helper.
- Resolve the active time source with `system_clock() if clock is None else clock`.
- Render `generated_at_utc` through `format_utc_timestamp(active_clock.utc_now())`.
- Inject `FrozenClock` from tests and patch the fingerprint runner to prove the CLI passes a
  deterministic timestamp into the payload builder.

## Boundaries

- The core `Clock` is the runtime time substrate.
- `format_utc_timestamp()` remains the timestamp string-shape authority.
- Inventory collection, payload shaping, Markdown rendering, fingerprint caching, and artifact
  comparison remain quality-tool inventory projection logic.
- This slice does not publish lifecycle events; quality inventory generation has no event consumer
  contract in this change.

## Alternatives Rejected

- Inject `Clock` into `build_quality_tool_inventory_payload()`. Rejected because the payload builder
  should receive generated time as data rather than become a runtime effect boundary.
- Add a quality-inventory timestamp helper. Rejected because it would duplicate the existing
  authorities: core `Clock` and the UTC formatter.
- Migrate every quality or compliance report timestamp. Rejected because those surfaces have
  different check-mode, evidence, or Chronicle semantics and need separate proof boundaries.
