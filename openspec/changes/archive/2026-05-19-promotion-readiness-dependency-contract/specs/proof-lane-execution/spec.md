# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Promotion Readiness Uses Allowed Observation Boundaries

Promotion-readiness checks MUST gather git workspace facts and host-environment readiness through
allowed process or command-plane observation boundaries rather than direct imports from disallowed
module scopes.

#### Scenario: promotion readiness avoids direct git and host-env module edges

- GIVEN `di-effect repo autonomy promotion-readiness` builds its readiness payload
- WHEN it observes branch, dirty state, upstream, or host-env readiness
- THEN it MUST use allowed process or command-plane boundaries for those observations
- AND `repo.autonomy` MUST NOT import disallowed git or host-env runtime modules for that payload
- AND the payload MUST remain read-only and fail-closed when those observations fail
