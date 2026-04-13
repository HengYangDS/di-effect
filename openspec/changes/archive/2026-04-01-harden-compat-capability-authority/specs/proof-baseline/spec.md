# Proof Baseline Specification Delta

______________________________________________________________________

## ADDED Requirements

### Requirement: Proof Gates Reject Redundant Compatibility Authority Wrappers

Repo-local proof gates MUST fail redundant shared passthrough wrappers around tracked compatibility
capability authorities, MUST fail stale wrapper allowlist entries, and MUST reject wrapper
exception entries that are anonymous or past review.

#### Scenario: proof lanes fail a redundant compatibility wrapper

- GIVEN a governed Python source defines a function whose body only forwards parameters unchanged to
  a tracked canonical compatibility authority
- WHEN pre-commit or policy proof gates evaluate the source
- THEN the proof baseline MUST fail the wrapper
- AND the failure MUST identify the wrapper function and canonical target

#### Scenario: stale wrapper allowlist residue fails locally

- GIVEN the tracked compatibility-authority policy still carries one wrapper allowlist entry
- AND the corresponding wrapper no longer exists in the governed scan roots
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the stale allowlist entry
- AND maintainers MUST remove the dead exception instead of preserving it as residue

#### Scenario: wrapper exception governance metadata is missing or stale

- GIVEN the tracked compatibility-authority policy carries a wrapper exception entry without owner,
  reason, or review expiry metadata, or with an expiry inside the configured review window
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the policy load
- AND maintainers MUST renew or retire the exception before merge
