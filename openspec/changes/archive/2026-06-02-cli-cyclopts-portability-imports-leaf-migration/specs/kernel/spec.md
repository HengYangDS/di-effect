## MODIFIED Requirements

### Requirement: Kernel CLI Runtime Defers Framework Imports Outside CLI Paths

The repository kernel MUST defer `click`, `typer`, and `cyclopts` imports until CLI-only code paths
actually use those frameworks. Non-CLI runtime helpers exported from
`di_effect_tooling.cli.runtime_support.runtime` MUST remain importable without eagerly loading
parser frameworks.

#### Scenario: cyclopts pilot portability-imports leaf binding preserves parity

- GIVEN the public `repo.check.portability.imports` leaf command is migrated to the Cyclopts pilot
  binding
- WHEN the command registry entry declares the command as `cyclopts_app`
- THEN the migrated command tool id MUST also be listed in the tracked CLI framework pilot authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke the migrated command through its Cyclopts `main(...)` entrypoint
- AND positional scan paths and `--targets-file` scoped-target expansion MUST remain available
- AND portability-import runtime behavior MUST remain callable without requiring root command-plane
  composition
