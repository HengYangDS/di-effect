## MODIFIED Requirements

### Requirement: Active Epoch Residue Fails Full-Scope Proof

The residue-boundary proof MUST scan active repository guidance and production source for retired
runtime or framework support markers, and active repairs MUST remove the marker surface rather than
adding a waiver or compatibility shell.

#### Scenario: active framework posture removes retired support markers

- GIVEN active blueprint or framework-admission source carries retired runtime or pydantic support
  marker strings as current guidance
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND maintainers MUST update the active surface to current Python 3.12+ epoch language or generic
  major-line validation logic
- AND the repair MUST NOT add a new exception allowlist, compatibility alias, or forwarding surface
