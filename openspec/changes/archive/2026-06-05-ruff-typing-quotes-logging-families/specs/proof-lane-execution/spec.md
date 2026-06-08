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

#### Scenario: Ruff quality policy enables typing, quote, and logging-format families

- GIVEN the governed Python Ruff scope has no remaining findings for typing-stub, quote-style, and
  logging-format rule families
- WHEN the canonical Ruff lint rule set is maintained
- THEN `PYI`, `Q`, and `G` MUST be enabled for the governed Python Ruff scope
- AND Ruff quote lint configuration MUST match the canonical Ruff formatter inline quote style
