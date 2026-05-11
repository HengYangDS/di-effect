# Design: Stabilize YouTrack admin recovery contract

## Decision

Keep `di_effect_tooling.work_tracking.admin_recovery.api` as the package-owned runtime
implementation and move CLI-only adaptation to the outer outer command layer.

---

---

## Rationale

- The recovery flow is reused by multiple entry surfaces, so package logic must stay importable
  without wrapper-only dependencies.
- The fix is behavioral maintenance, not a new capability, so it belongs under `runtime-readiness`.
- The operator guide should point to the tracked env overlay path instead of an implicit string.

---

## Consequences

- The package module owns recovery behavior and validation-friendly imports.
- Script wrappers continue to own CLI-facing adaptation and output concerns.
- The change remains small enough to archive immediately after merge.
