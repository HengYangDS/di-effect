# Proof Baseline Specification Delta

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Proof Lanes Use Mature Dependency Hygiene Backends

Governed package changes MUST prove that runtime imports align with declared dependency ownership
through one canonical mature-tool backend before merge.

#### Scenario: canonical deptry runner fails governed dependency drift

- GIVEN a governed package under `packages/*` changes Python sources, package dependency
  declarations, or the tracked deptry policy
- WHEN the repository executes the canonical deptry runner in pre-commit or policy lanes
- THEN proof-baseline governance MUST fail `DEP001`, `DEP003`, and `DEP004` findings for the
  affected package set
- AND bounded repository-specific waivers MUST come only from the tracked deptry policy surface
- AND deptry MUST be published as active backend evidence rather than remaining under a central
  tool-first exception
