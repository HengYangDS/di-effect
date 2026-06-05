# Design: Governance Runtime Clock Records

---

## Boundary

This change deliberately avoids adding runtime lifecycle events. The runtime envelope already builds
records consumed by evidence publishers and Chronicle publishers. The missing primitive is not
another event entity; it is a deterministic runtime timestamp sourced from the injected core clock.

## Runtime Timestamp

`GovernanceTransitionRuntime.run_intent()` obtains one `recorded_at_utc` value from
`GovernanceEffectEnv.clock.utc_now()` after the governance plan has been produced and before the
runtime outcome is built. The same value is reused across:

- `TransitionRun.started_at`
- `TransitionRun.finished_at`
- run metadata
- evidence metadata
- Chronicle candidate payload
- outcome metadata

This keeps one source of runtime time for the outcome envelope instead of letting each record layer
obtain local time independently.

## Failure Semantics

Clock failure is a runtime capability failure and therefore remains in the `Result` channel as a
typed `GovernanceError`. The failure stage is `run`, and details name `clock.utc_now`.

## Alternatives

- Add more event bus publication from `GovernanceTransitionRuntime`. Rejected because runtime record
  construction is the current semantic gap; more events would duplicate observability without
  improving runtime fact determinism.
- Stamp only Chronicle candidates. Rejected because run and evidence records would still lack a
  shared runtime time source.
- Add a new runtime envelope type. Rejected because the existing transition contracts already carry
  the needed fields.
