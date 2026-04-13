# Delta for package-isolation

______________________________________________________________________

## ADDED Requirements

### Requirement: Assembly Dependency Contract Interfaces Stay Canonical

Package isolation validation MUST expose one canonical assembly dependency contract policy interface
and one canonical gate entrypoint. Legacy tier-dependency aliases MUST not remain as the steady-state
compatibility surface.

#### Scenario: package boundary validation uses canonical naming only

- GIVEN package boundary validation is executed from repo-local policy gates or operator docs
- WHEN maintainers resolve the governing policy module or gate entrypoint
- THEN they MUST use the canonical assembly dependency contract surfaces
- AND legacy tier-dependency alias modules, scripts, and environment-variable names MUST not be
  required

#### Scenario: obsolete compatibility residue is removed from active governance surfaces

- GIVEN active docs, release notes, or lint baselines describe package boundary validation
- WHEN maintainers update or validate the repo
- THEN those active surfaces MUST refer to assembly dependency contracts instead of tier dependencies
- AND deleted alias tests or modules MUST not remain in active lint baselines
