# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

Tracked skill proofs MUST support explicit composition and conflict-resolution cases in the single
proof ledger so the portfolio can prove multi-skill routing behavior without replacing the required
lifecycle case kinds or creating relationship side registries.

#### Scenario: workspace control-plane relation proofs stay bootstrap-owned

- GIVEN `di-effect-agent-workspace-bootstrap` declares coactivation with
  `di-effect-control-plane-task-coordination` for workspace readiness that must verify or consume
  control-plane sync-state
- WHEN `.config/tooling/repo/skill_proofs.yaml` proves a workspace bootstrap update that also checks
  control-plane readiness, peer-state routing, or sync-state evidence
- THEN the composition case MUST be owned by the `di-effect-agent-workspace-bootstrap` suite
- AND `expected_primary_skill` MUST remain `di-effect-agent-workspace-bootstrap`
- AND `di-effect-control-plane-task-coordination` MUST appear only as a supporting skill for
  coordination readiness rather than replacing the workspace bootstrap owner
