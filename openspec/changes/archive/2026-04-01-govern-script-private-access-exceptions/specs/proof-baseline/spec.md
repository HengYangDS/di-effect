# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Proof Gates Reject Cross-Module Script Private Access

Repo-local proof gates MUST fail cross-module imports of private script surfaces outside the tracked
policy exceptions, MUST fail stale private-access allowlist entries, and MUST reject exception
entries that are anonymous or past review.

#### Scenario: stale private-access allowlist residue fails locally

- GIVEN the tracked script-private-access policy still carries one allowlist pair
- AND the corresponding private import no longer occurs in the governed scan roots
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the stale allowlist pair
- AND maintainers MUST remove the dead exception instead of preserving it as residue

#### Scenario: private-access exception governance metadata is missing or stale

- GIVEN the tracked script-private-access policy carries one exception entry without owner, reason,
  or review expiry metadata, or with an expiry inside the configured review window
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the policy load
- AND maintainers MUST renew or retire the exception before merge
