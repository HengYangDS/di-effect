# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

Tracked skill proofs MUST support explicit composition and conflict-resolution cases in the single
proof ledger so the portfolio can prove multi-skill routing behavior without replacing the required
lifecycle case kinds or creating relationship side registries.

#### Scenario: control-plane infrastructure relation proofs stay coordination-owned

- GIVEN `di-effect-control-plane-task-coordination` declares coactivation with
  `di-effect-repo-infrastructure-governance` for control-plane task-state, lease, sync-state, or
  commit-guardrail mechanism work that also touches tracked repo configuration
- WHEN `.config/tooling/repo/skill_proofs.yaml` proves a control-plane mechanism update that also
  requires repo baseline or `.config/` governance evidence
- THEN the composition case MUST be owned by the `di-effect-control-plane-task-coordination` suite
- AND `expected_primary_skill` MUST remain `di-effect-control-plane-task-coordination`
- AND `di-effect-repo-infrastructure-governance` MUST appear only as a supporting skill for
  baseline/config governance rather than replacing the control-plane coordination owner
