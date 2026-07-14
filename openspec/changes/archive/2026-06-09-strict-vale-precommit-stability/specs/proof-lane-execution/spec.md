# Delta for proof-lane-execution

---

## RENAMED Requirements

### Requirement: Strict Vale Pre-commit Batches Run Serially

- FROM: Strict Vale Pre-commit Batches Run Serially
- TO: Strict Vale Pre-commit Runs One Canonical Scope Invocation

---

## MODIFIED Requirements

### Requirement: Strict Vale Pre-commit Runs One Canonical Scope Invocation

The strict Vale pre-commit hook MUST run through one canonical strict-audit invocation and MUST NOT
accept pre-commit filename batches.

#### Scenario: full-lane Markdown scope delegates batching to strict-audits

- FROM Scenario: full-lane Markdown scope avoids concurrent Vale subprocesses
- TO Scenario: full-lane Markdown scope delegates batching to strict-audits
- GIVEN `.pre-commit-config.yaml` defines `strict-vale-changed`
- WHEN full-lane pre-commit runs with many Markdown files
- THEN the hook MUST set `pass_filenames: false`
- AND the hook MUST set `require_serial: true`
- AND the hook MUST continue invoking
  `di-effect repo check quality strict-audits --mode vale --no-cache`
- AND strict-audits MUST own Vale scope selection instead of pre-commit xargs file batches
