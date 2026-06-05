# Design: Data Map Snapshot Clock Boundary

---

## Boundary Decision

`build_data_map_snapshot()` is an artifact projection helper. It already accepts `snapshot_time`, so
the runtime shell should provide that fact explicitly instead of letting the projection helper or a
stdlib helper own the runtime clock.

The shape is intentionally small:

```text
data-map generation main -> Clock.utc_now() -> build_data_map_snapshot(snapshot_time=...) -> JSON
```

Tests inject `FrozenClock` through the runtime shell's keyword-only `clock` parameter. Normal
command execution uses `system_clock()` as the documented bridge for non-effect command shells.

## Rejected Alternatives

- Add `clock` to `build_data_map_snapshot()`. Rejected because the builder already has the required
  data input and should not own runtime time.
- Remove the builder's local default timestamp now. Rejected for this slice because external callers
  may still rely on the helper default; the repo-owned runtime shell can be hardened without
  widening the blast radius.
- Introduce a data-map runtime service. Rejected because this change only binds one artifact
  generation timestamp to the existing core substrate.
