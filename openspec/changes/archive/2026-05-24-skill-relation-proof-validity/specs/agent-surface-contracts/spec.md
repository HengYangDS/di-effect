# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

Tracked skill proofs MUST support explicit composition and conflict-resolution cases in the single
proof ledger so the portfolio can prove multi-skill routing behavior without replacing the required
lifecycle case kinds or creating relationship side registries.

#### Scenario: relation coverage accepts only passing proof cases

- GIVEN `.config/tooling/repo/skill_proofs.yaml` includes a `composition_activation` or
  `conflict_resolution` case that names relation participants
- WHEN skill-proof builds activation-contract-derived relation coverage
- THEN the relation MUST be marked covered only if the proof case passes static proof validation
- AND a warning or failing proof case MUST NOT satisfy required, recommended, or optional relation
  coverage
- AND the report MUST keep the case finding visible while leaving the declared relation uncovered
  until valid proof evidence exists
