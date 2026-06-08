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

#### Scenario: Ruff remains the sole Python lint and format owner

- GIVEN Python lint and format gates are maintained under the repository proof lanes
- WHEN `.config/lint/python` layout policy is evaluated
- THEN Ruff check and Ruff format MUST remain the blocking Python lint and format owners
- AND retired Flake8 configuration files such as `.config/lint/python/flake8.ini` MUST be rejected
  by config layout policy
