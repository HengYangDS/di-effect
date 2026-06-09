# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Strict Vale Pre-commit Batches Run Serially

The strict Vale pre-commit hook MUST serialize pre-commit file batches while preserving the
canonical file-scoped strict audit command.

#### Scenario: full-lane Markdown scope avoids concurrent Vale subprocesses

- GIVEN `.pre-commit-config.yaml` defines `strict-vale-changed`
- WHEN full-lane pre-commit runs with many Markdown files
- THEN the hook MUST set `require_serial: true`
- AND the hook MUST continue invoking
  `di-effect repo check quality strict-audits --mode vale --no-cache`
- AND the hook MUST keep pre-commit file scoping instead of replacing it with a separate full-scope
  Vale surface
