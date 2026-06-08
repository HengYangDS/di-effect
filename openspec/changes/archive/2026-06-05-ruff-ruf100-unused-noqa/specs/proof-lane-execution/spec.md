# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Pre-commit Uses a Safe File-Scoped Fast Path

The repository pre-commit hook MUST prefer explicit file-scoped execution only when staged files do
not overlap unstaged working-tree edits, MUST narrow autofix-only retries to the auto-fixed file
set, and MUST default ordinary local commit traffic to a tracked fast-lane config with
host-preferred execution while preserving the canonical full config and Docker fallback for heavy
enforcement. When that fast-lane config is selected, the hook MUST keep hook-applied modification
detection scoped to the resolved file set instead of probing the entire repository diff surface.

#### Scenario: Ruff quality policy rejects stale or invalid suppressions

- GIVEN Ruff suppressions are maintained in package, tool, hook, test, and bootstrap Python files
- WHEN the canonical Ruff lint rule set is maintained
- THEN `RUF100`, `RUF101`, `RUF102`, `RUF103`, and `RUF104` MUST be explicitly selected by the
  normal Ruff check lane
- AND stale, redirected, invalid, or unmatched Ruff suppressions MUST be fixed rather than left as
  audit noise
