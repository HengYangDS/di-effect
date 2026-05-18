## ADDED Requirements

### Requirement: Design-Prep Central Capability Registry Residue Stays Evidence-Only

Tracked design-prep resolution decisions MUST reject retained central capability-registry variants
when live capability metadata is owned by capability-local profiles.

#### Scenario: central capability registry alias residue is rejected

- GIVEN the live OpenSpec taxonomy owns capability profile metadata through
  `openspec/specs/<capability>/capability.toml`
- AND a retained design-prep central capability registry variant adds alias fields outside that live
  owner surface
- WHEN tracked exact-path resolutions classify the retained central registry variant with decision
  `rejected`
- THEN terminal accounting MUST convert that path to `closed_rejected`
- AND tooling MUST continue to aggregate live topology metadata from capability-local profiles
