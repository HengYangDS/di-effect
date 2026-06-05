## MODIFIED Requirements

### Requirement: Active Epoch Residue Fails Full-Scope Proof

The residue-boundary proof MUST scan active repository guidance and fail closed when current
surfaces present retired Python 3.6, py36, Pydantic 1 support claims, or retired typing-backport
guidance as active authority.

#### Scenario: active decision guidance cannot recommend retired typing backports

- GIVEN an active ADR template or accepted ADR recommends using `typing_extensions` as an admitted
  missing-surface typing backport
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND active decision guidance MUST direct authors to stdlib typing surfaces unless a new governed
  Python portability contract admits future typing-backport use
