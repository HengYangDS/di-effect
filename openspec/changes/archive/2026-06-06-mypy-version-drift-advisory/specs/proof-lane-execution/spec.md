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

#### Scenario: mypy quality lane surfaces runtime version drift

- GIVEN root dev requirements declare an exact mypy version pin
- WHEN the canonical mypy quality lane probes a selected Python interpreter
- THEN the lane MUST compare the interpreter's installed mypy version with the exact dev
  requirements pin
- AND version drift MUST be emitted as an advisory that identifies the selected interpreter,
  expected version, discovered version, and override path for remediation
