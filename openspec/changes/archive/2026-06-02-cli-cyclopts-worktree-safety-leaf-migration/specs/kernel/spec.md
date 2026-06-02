## MODIFIED Requirements

### Requirement: Kernel CLI Runtime Defers Framework Imports Outside CLI Paths

The repository kernel MUST defer `click`, `typer`, and `cyclopts` imports until CLI-only code paths
actually use those frameworks. Non-CLI runtime helpers exported from
`di_effect_tooling.cli.runtime_support.runtime` MUST remain importable without eagerly loading
parser frameworks.

#### Scenario: cyclopts pilot worktree safety leaf bindings preserve parity

- GIVEN worktree safety public command-plane leaf commands are migrated to the Cyclopts pilot
  binding
- WHEN each command registry entry declares the command as `cyclopts_app`
- THEN every migrated command tool id MUST also be listed in the tracked CLI framework pilot
  authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke every migrated command through its Cyclopts `main(...)` entrypoint
- AND primary-branch, primary-mutation, and single-writer runtime behavior MUST remain callable
  without requiring root command-plane composition
