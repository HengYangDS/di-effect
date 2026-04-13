# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Runtime Dependency Metadata Uses One Canonical Entry Per Requirement Name

Package runtime dependency metadata MUST keep exactly one canonical dependency entry for each
requirement name unless distinct markers or extras make multiple variants semantically necessary.

#### Scenario: duplicate runtime dependency without distinct semantics is removed

- GIVEN a package `pyproject.toml` lists the same requirement name more than once with identical
  semantics
- WHEN package metadata is normalized or reviewed
- THEN the duplicate entry MUST be removed
- AND the remaining entry MUST stay in the formatter-owned canonical position

#### Scenario: distinct marker variants remain allowed

- GIVEN a package dependency uses the same requirement name with different Python-version markers
- WHEN package metadata is normalized or reviewed
- THEN the marker-distinct variants MAY remain
- AND the ordering MUST continue to follow the canonical pyproject layout rules
