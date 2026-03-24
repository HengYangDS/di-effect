# Design: Adjust temporal catchup window zero semantics

---

## Context

Temporal schedule maintenance currently treats catchup-window values too literally, which makes `catchup_window_seconds=0` ambiguous. The intended operator meaning is "disable backfill", but the runtime contract does not encode that explicitly.

---

## Goals / Non-Goals

**Goals:**

- Make non-positive catchup-window values mean backfill is disabled.
- Keep the resolver logic small and straightforward to test.
- Preserve every other schedule command behavior.

**Non-Goals:**

- Change overlap-policy defaults.
- Redesign Temporal schedule creation semantics.
- Touch unrelated runtime doctor commands.

---

## Decisions

- Normalize catchup-window resolution in `manage_temporal_schedules.py` so zero and negative values map to a disabled backfill path.
- Keep the change inside the existing resolver instead of layering special-case checks throughout the command flow.
- Update unit tests to lock the zero-semantics contract in place.

---

## Risks / Trade-offs

- [Risk] Operators may rely on the old literal-zero behavior implicitly. -> Mitigation: encode the new meaning in tests and command help so the contract is explicit.
- [Risk] A narrow resolver patch could miss downstream callers. -> Mitigation: keep all catchup-window interpretation in one helper and validate the command end-to-end.

---

## Migration Plan

1. Update the catchup-window resolver to treat non-positive values as disabled backfill.
1. Refresh schedule-command tests to cover zero and negative inputs.
1. Re-run Temporal schedule validation to confirm no regressions.
