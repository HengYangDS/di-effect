## MODIFIED Requirements

### Requirement: Active Epoch Residue Fails Full-Scope Proof

The residue-boundary proof MUST scan active repository guidance and fail closed when current
surfaces present retired Python 3.6, py36, or Pydantic 1 support claims as active authority.

#### Scenario: active CI guidance cannot preserve retired optional Pydantic split lanes

- GIVEN `.config/ci/` contains active hosted CI guidance, templates, scripts, emulators, or policy
  data
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST scan those CI surfaces for active epoch residue
- AND Pydantic 1, `optional-pydantic1`, or Pydantic v1/v2 split-lane claims MUST be reported before
  merge
- AND current CI guidance MUST describe terminal `optional-pydantic{,-profile}` lanes as Pydantic 2
  optional proof lanes
