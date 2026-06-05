# Design: OpenLineage Command Clock Boundary

---

## Boundary Decision

`openlineage_run_event()` is a provider payload adapter. It already accepts `event_time`, so it
should not grow a `Clock` parameter only to compensate for one command caller. The command is the
runtime boundary that decides when the sample event is emitted; therefore the command obtains one
UTC timestamp from the core clock and passes it into the adapter.

The shape is intentionally small:

```text
command main -> Clock.utc_now() -> openlineage_run_event(event_time=...) -> HTTP POST
```

Tests inject `FrozenClock` through the command's keyword-only `clock` parameter. Normal CLI
execution uses `system_clock()` as the documented bridge for non-effect command shells.

## Rejected Alternatives

- Add `clock` to `openlineage_run_event()`. Rejected because the adapter already has the required
  data input and should not own runtime time.
- Add a lineage-specific event bus or runtime service. Rejected because this command is only a
  sample emitter and OpenLineage remains a transport/projection target, not semantic authority.
- Remove the adapter's local default timestamp now. Rejected for this slice because external callers
  may still rely on the existing helper default; this change hardens the repo-owned command boundary
  without widening the blast radius.
