## MODIFIED Requirements

### Requirement: Active Epoch Residue Fails Full-Scope Proof

The residue-boundary proof MUST scan active repository guidance and fail closed when current
surfaces present removed-runtime or non-canonical optional Pydantic support claims as active authority.

#### Scenario: active CI guidance must use canonical optional Pydantic lanes

- GIVEN `.config/ci/` contains active hosted CI guidance, templates, scripts, emulators, or policy
  data
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST scan those CI surfaces for active epoch residue
- AND non-canonical optional Pydantic identity claims MUST be reported before
  merge
- AND current CI guidance MUST describe terminal `optional-pydantic{,-profile}` lanes as Pydantic
  optional proof lanes
