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

#### Scenario: Ruff quality policy enables zero-debt exact rules

- GIVEN Ruff families still contain known debt or formatter-conflicting rules
- AND selected exact rules from those families have no remaining findings in the governed Python
  scope
- WHEN the canonical Ruff lint rule set is maintained
- THEN `COM818`, `FLY002`, `INP001`, `PERF101`, `PERF102`, `PERF203`, `PERF401`, `PERF402`,
  `PERF403`, `TC001`, `TC002`, `TC003`, `TC004`, `TC005`, `TC006`, `TC007`, `TC008`, and `TC010`
  MUST be explicitly selected by the normal Ruff check lane
- AND formatter-conflicting or type-checker-sensitive rules MUST remain outside the blocking lane
  until they have a validated migration path
