# proof-baseline Spec Delta

## ADDED Requirements

### Requirement: Active Epoch Residue Fails Full-Scope Proof

The residue-boundary proof MUST scan active repository guidance and fail closed when current
surfaces present pre-floor Python, runtime-floor, or version-suffixed optional Pydantic support
claims as active authority.

#### Scenario: active docs cannot preserve retired runtime guidance

- GIVEN an active ADR, data-platform guide, blueprint, extraction corpus note, example, skill
  reference, package file, tool file, or githook surface contains a pre-floor Python support-window
  marker, runtime-floor support marker, or version-suffixed optional Pydantic support marker
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND maintainers MUST update the active surface to the current Python 3.12 epoch or move the fact
  into historical archive evidence

#### Scenario: historical records remain outside active residue authority

- GIVEN archived OpenSpec history or release history records contain pre-floor Python or Pydantic 1
  facts as historical evidence
- WHEN the residue-boundary proof scans active repository surfaces
- THEN the proof MUST NOT require rewriting archived or release-history records as current guidance
- AND active documentation MUST still fail if it repeats those facts as live support policy
