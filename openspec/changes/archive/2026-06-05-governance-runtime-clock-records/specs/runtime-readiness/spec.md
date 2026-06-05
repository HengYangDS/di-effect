# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Governance Runtime Records Use Injected Clock

Governance runtime outcome construction MUST use the injected core `Clock` as the time source for
runtime records. Runtime records MUST NOT obtain local wall-clock time independently when an effect
environment already provides a clock capability.

#### Scenario: runtime outcome records share one injected timestamp

- GIVEN `GovernanceTransitionRuntime.run_intent()` has produced a governance plan
- WHEN it builds the transition run, evidence bundle metadata, outcome metadata, and Chronicle
  candidate payload
- THEN those records MUST use one timestamp from the injected runtime clock
- AND the timestamp MUST be deterministic under a frozen clock

#### Scenario: runtime clock failure stays in the Result channel

- GIVEN a governance runtime environment has an injected clock that fails
- WHEN the runtime envelope attempts to build outcome records
- THEN the runtime MUST return `Result.failure` with a typed `GovernanceError`
- AND the failure details MUST name `clock.utc_now`
