# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

Tracked skill proofs MUST support explicit composition and conflict-resolution cases in the single
proof ledger so the portfolio can prove multi-skill routing behavior without replacing the required
lifecycle case kinds or creating relationship side registries.

#### Scenario: workspace guide relation proofs stay bootstrap-owned

- GIVEN `di-effect-agent-workspace-bootstrap` declares coactivation with
  `di-effect-knowledge-surface-governance` for tracked agentic workspace guide updates
- WHEN `.config/tooling/repo/skill_proofs.yaml` proves an agent workspace bootstrap update that also
  refreshes `docs/operations/agentic-workspace.md`
- THEN the composition case MUST be owned by the `di-effect-agent-workspace-bootstrap` suite
- AND `expected_primary_skill` MUST remain `di-effect-agent-workspace-bootstrap`
- AND `di-effect-knowledge-surface-governance` MUST appear only as a supporting skill for governed
  documentation obligations
