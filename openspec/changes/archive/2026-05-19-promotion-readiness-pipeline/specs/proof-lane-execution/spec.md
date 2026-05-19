# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Strict Pre-Push Uses Direct Host-Safe Proof Steps When Available

The repository strict pre-push lane MUST decompose hosted-template validation, changed-only policy,
and changed-test proof into direct host-safe steps whenever those proof surfaces are explicitly
marked host-safe, rather than routing the same proof back through Docker-first CI orchestration.

#### Scenario: promotion readiness front-loads strict publication blockers

- GIVEN a task has completed implementation proof and is approaching closeout or publication
- WHEN `di-effect repo autonomy promotion-readiness --run-checks --strict` runs
- THEN the payload MUST report host-env readiness, coordination attention, active OpenSpec state,
  generated-artifact graph checks, whitespace diff checks, and changed-test proof state
- AND the payload MUST be fail-closed when checks have not run or any gate fails
- AND failed generated-artifact gates MUST include the remediation command that updates the relevant
  tracked artifact

#### Scenario: host-env bootstrap is serialized before command probes run

- GIVEN multiple local commands enter the root `di-effect` wrapper while the canonical host
  environment is missing or import-incomplete
- WHEN pixi install or locked-requirements sync is needed
- THEN the wrapper MUST serialize bootstrap writes with a worktree-local lock
- AND a follow-up entrant MUST re-check import readiness after acquiring the lock before installing
  requirements
- AND command probes MUST NOT concurrently write the same pixi host environment
