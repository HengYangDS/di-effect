# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Runtime-owned Python proof tools take precedence over ambient wrappers

Repository proof commands that discover Python executables MUST prefer a matching executable
colocated with the active interpreter before falling back to ambient `PATH` candidates.

#### Scenario: stale ambient Import Linter wrapper cannot supersede the active runtime

- GIVEN the active interpreter provides a working `lint-imports` executable
- AND ambient `PATH` contains a same-named wrapper whose interpreter is unavailable
- WHEN `di-effect repo check quality import-linter` runs
- THEN the command MUST invoke the executable colocated with the active interpreter
- AND the configured Import Linter contracts MUST execute without relying on the stale wrapper

#### Scenario: host tool remains available when the active runtime has no sibling

- GIVEN the active interpreter has no executable matching a requested tool name
- AND ambient `PATH` resolves that tool name
- WHEN repository command discovery resolves the executable
- THEN it MUST return the ambient `PATH` executable
