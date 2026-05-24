# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

Tracked skill proofs MUST support explicit composition and conflict-resolution cases in the single
proof ledger so the portfolio can prove multi-skill routing behavior without replacing the required
lifecycle case kinds or creating relationship side registries.

#### Scenario: CI runtime code-fix relation proofs stay parity-owned

- GIVEN `di-effect-ci-runtime-parity-diagnosis` declares coactivation with
  `di-effect-code-change-implementation` for hosted, remote, or emulator bootstrap drift that
  requires package or test edits
- WHEN `.config/tooling/repo/skill_proofs.yaml` proves a CI runtime parity update that diagnoses
  runner divergence and repairs shared bootstrap or transport code
- THEN the composition case MUST be owned by the `di-effect-ci-runtime-parity-diagnosis` suite
- AND `expected_primary_skill` MUST remain `di-effect-ci-runtime-parity-diagnosis`
- AND `di-effect-code-change-implementation` MUST appear only as a supporting skill for package or
  test implementation work
