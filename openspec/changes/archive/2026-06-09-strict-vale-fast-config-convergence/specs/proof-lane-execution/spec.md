# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Strict Vale Pre-commit Runs One Canonical Scope Invocation

The strict Vale pre-commit hook MUST run through one canonical strict-audit invocation and MUST NOT
accept pre-commit filename batches.

#### Scenario: pre-commit Markdown lanes delegate batching to strict-audits

- FROM Scenario: full-lane Markdown scope delegates batching to strict-audits
- TO Scenario: pre-commit Markdown lanes delegate batching to strict-audits
- GIVEN `.pre-commit-config.yaml` and `.pre-commit-fast.yaml` define `strict-vale-changed`
- WHEN either pre-commit lane runs with many Markdown files
- THEN each hook MUST set `pass_filenames: false`
- AND each hook MUST set `require_serial: true`
- AND each hook MUST continue invoking
  `di-effect repo check quality strict-audits --mode vale --no-cache`
- AND strict-audits MUST own Vale scope selection instead of pre-commit xargs file batches
