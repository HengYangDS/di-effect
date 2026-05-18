## ADDED Requirements

### Requirement: Design-Prep Stale Command-Policy Configs Stay Evidence-Only

Tracked design-prep resolution decisions MUST allow exact stale command-policy config variants to
close as rejected evidence when absorbing them would regress current command-plane, provider, lint,
CLI, or module-boundary policy.

#### Scenario: stale command-policy config paths close through exact decisions

- GIVEN retained design-prep terminal entries for command-policy config files
- AND current `dev` owns newer command-plane, py36 LTS, provider, lint, CLI, and module-boundary
  policy for those subjects
- WHEN tracked exact-path resolutions classify the stale retained variants with decision `rejected`
- THEN terminal accounting MUST convert those paths to `closed_rejected`
- AND the default triage report MUST exclude those paths from open config-policy follow-up buckets
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: possible future-value config deltas remain queued

- GIVEN other retained design-prep config-policy entries may contain future design material or
  implementation candidates
- WHEN stale command-policy config decisions are applied
- THEN unrelated config-policy paths MUST remain queued
- AND their next action MUST require a dedicated review or implementation slice
