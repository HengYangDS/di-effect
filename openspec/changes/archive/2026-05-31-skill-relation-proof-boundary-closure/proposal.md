# Proposal: skill-relation-proof-boundary-closure

## Why

Skill relation proof cases already declare `expected_primary_skill` and, for composition,
`expected_supporting_skills`, but several accepted cases do not name the relation boundary in their
acceptance statements. The scanner reports these as `proof_case_weak_relation_acceptance`
opportunities, which leaves relation proof quality as advisory instead of blocking repeatable
regression.

Phase 6 closure needs skill composition and conflict decisions to be stable proof surfaces, not just
descriptive rows. A relation proof should fail when it omits the primary/supporting or
primary/conflict boundary it claims to prove.

## What Changes

- Upgrade weak relation-proof acceptance from warning to failing proof finding.
- Update current proof ledger relation cases to name primary/supporting or primary/conflict
  boundaries explicitly.
- Add focused test coverage for the fail-level relation acceptance gate.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-relation-proof-quality; reuse=extend; change=relation
  proof acceptance becomes a blocking proof-strength requirement.

## Non-Goals

- Changing activation relation authority in `skill_activation_contracts.toml`.
- Adding new skills, storage backends, or parser dependencies.
- Executing natural-language proof prompts.
