# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

Tracked skill proofs MUST support explicit composition and conflict-resolution cases in the single
proof ledger so the portfolio can prove multi-skill routing behavior without replacing the required
lifecycle case kinds or creating relationship side registries.

#### Scenario: local-reproduced CI gate failures stay quality-owned

- GIVEN `di-effect-quality-gate-triage` declares coactivation with
  `di-effect-ci-runtime-parity-diagnosis`
- WHEN `.config/tooling/repo/skill_proofs.yaml` proves a conflict where a hosted CI failure
  reproduces locally with the same gate error and no runner, cache, artifact, interpreter, or
  checkout drift
- THEN the conflict-resolution case MUST be owned by the `di-effect-quality-gate-triage` suite
- AND `expected_primary_skill` MUST remain `di-effect-quality-gate-triage`
- AND `di-effect-ci-runtime-parity-diagnosis` MUST be named as the forbidden non-owner for that
  identical local and remote gate failure
