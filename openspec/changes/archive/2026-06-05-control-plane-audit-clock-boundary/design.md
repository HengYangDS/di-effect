# Design: Control Plane Audit Clock Boundary

---

## Boundary Decision

`build_control_plane_audit_payload()` is a report projection helper. It already requires
`generated_at`, so the CLI runtime should provide that fact explicitly from a core clock bridge
instead of calling a wall-clock helper directly.

The shape is intentionally small:

```text
control-plane-audit _run -> Clock.utc_now() -> format_utc_timestamp(...) -> build payload
```

Tests inject `FrozenClock` through `_run(..., clock=...)`. Normal command execution uses
`system_clock()` as the documented bridge for non-effect CLI shells. The timestamp formatter is pure
and preserves the prior `utc_now()` output shape.

## Rejected Alternatives

- Add `clock` to `build_control_plane_audit_payload()`. Rejected because the builder already has the
  required generated-time input and should not own runtime time.
- Change the generated timestamp to `datetime.isoformat()`. Rejected because this slice only changes
  the runtime time source; preserving the existing `Z` shape avoids unnecessary artifact churn.
- Introduce an OpenSpec audit runtime service. Rejected because this change only binds one generated
  evidence timestamp to the existing core substrate.
