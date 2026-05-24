# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

Tracked skill proofs MUST support explicit composition and conflict-resolution cases in the single
proof ledger so the portfolio can prove multi-skill routing behavior without replacing the required
lifecycle case kinds or creating relationship side registries.

#### Scenario: OpenSpec DEC relation proofs stay governance-owned

- GIVEN `di-effect-openspec-governance` declares coactivation with
  `di-effect-knowledge-surface-governance` for accepted OpenSpec governance DEC updates
- WHEN `.config/tooling/repo/skill_proofs.yaml` proves an OpenSpec governance proposal that also
  refreshes `docs/dec/accepted/dec-001-open-spec-governance.md`
- THEN the composition case MUST be owned by the `di-effect-openspec-governance` suite
- AND `expected_primary_skill` MUST remain `di-effect-openspec-governance`
- AND `di-effect-knowledge-surface-governance` MUST appear only as a supporting skill for governed
  DEC metadata and documentation obligations
