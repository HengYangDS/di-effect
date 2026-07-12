## MODIFIED Requirements

### Requirement: Active Epoch Residue Fails Full-Scope Proof

The residue-boundary proof MUST scan active repository guidance and fail closed when current
surfaces present pre-floor Python, runtime-floor, version-suffixed optional Pydantic support claims,
retired typing-backport guidance, retired typing-backport executable lane markers, retired
control-plane session-conflict alias markers, retired config-extension alias markers, retired JSON
config-section compatibility markers, or retired bootstrap config no-op markers as active authority.

#### Scenario: active source cannot preserve retired bootstrap config no-ops

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired bootstrap
  config no-op markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those markers only as forbidden-surface evidence
