# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

Tracked skill proofs MUST support explicit composition and conflict-resolution cases in the single
proof ledger so the portfolio can prove multi-skill routing behavior without replacing the required
lifecycle case kinds or creating relationship side registries.

#### Scenario: repo infrastructure code relation proofs stay baseline-owned

- GIVEN `di-effect-repo-infrastructure-governance` declares coactivation with
  `di-effect-code-change-implementation` for repo baseline enforcement implementation under package
  or test paths
- WHEN `.config/tooling/repo/skill_proofs.yaml` proves a repo baseline rule update implemented
  through module-layout, governed-Python, policy-front-door, or focused test code
- THEN the composition case MUST be owned by the `di-effect-repo-infrastructure-governance` suite
- AND `expected_primary_skill` MUST remain `di-effect-repo-infrastructure-governance`
- AND `di-effect-code-change-implementation` MUST appear only as a supporting skill for package and
  test implementation discipline
