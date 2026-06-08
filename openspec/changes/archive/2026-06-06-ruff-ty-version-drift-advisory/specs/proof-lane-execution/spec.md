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

#### Scenario: Ruff quality lane surfaces runtime version drift

- GIVEN root dev requirements declare an exact Ruff version pin
- WHEN the canonical Ruff quality lane runs through the current Python interpreter
- THEN the lane MUST compare the interpreter's installed Ruff package version with the exact dev
  requirements pin
- AND version drift MUST be emitted as a non-blocking advisory that identifies the interpreter,
  expected version, and discovered version

#### Scenario: ty quality lane surfaces runtime version drift

- GIVEN root dev requirements declare an exact ty version pin
- WHEN the canonical ty quality lane resolves the ty executable
- THEN the lane MUST compare the executable's reported ty version with the exact dev requirements
  pin
- AND version drift MUST be emitted as a non-blocking advisory that identifies the executable,
  expected version, and discovered version
