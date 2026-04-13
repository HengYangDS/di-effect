# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Proof Gates Reject Path-Resolution Passthrough Wrappers

Repo-local proof gates MUST fail redundant path-resolution passthrough wrappers outside the tracked
policy exceptions, MUST fail stale wrapper allowlist entries, and MUST reject exception entries
that are anonymous or past review.

#### Scenario: proof lanes fail a redundant path-resolution wrapper

- GIVEN a governed Python source defines a function whose body only forwards parameters unchanged to
  a tracked canonical path resolver helper
- WHEN the proof gate evaluates the source
- THEN the proof baseline MUST fail the wrapper
- AND the failure MUST identify the wrapper function and canonical resolver helper

#### Scenario: stale path-resolution wrapper allowlist residue fails locally

- GIVEN the tracked path-resolution-wrapper policy still carries one wrapper allowlist entry
- AND the corresponding wrapper no longer exists in the governed scan roots
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the stale allowlist entry
- AND maintainers MUST remove the dead exception instead of preserving it as residue

#### Scenario: path-resolution wrapper exception governance metadata is missing or stale

- GIVEN the tracked path-resolution-wrapper policy carries one exception entry without owner,
  reason, or review expiry metadata, or with an expiry inside the configured review window
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the policy load
- AND maintainers MUST renew or retire the exception before merge
