## MODIFIED Requirements

### Requirement: Kernel CLI Runtime Defers Framework Imports Outside CLI Paths

The repository kernel MUST defer `click`, `typer`, and `cyclopts` imports until CLI-only code paths
actually use those frameworks. Non-CLI runtime helpers exported from
`di_effect_tooling.cli.runtime_support.runtime` MUST remain importable without eagerly loading
parser frameworks.

#### Scenario: cyclopts pilot CLI proof leaf bindings preserve parity

- GIVEN the public CLI proof leaves `repo.check.cli.help-contract`, `repo.check.cli.smoke`, and
  `repo.check.cli.completions` are migrated to Cyclopts pilot bindings
- WHEN each command registry entry declares the command as `cyclopts_app`
- THEN every migrated command tool id MUST also be listed in the tracked CLI framework pilot
  authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke every migrated command through its Cyclopts `main(...)` entrypoint
- AND help lock writing, help lock checking, smoke path scoping, smoke version/cache controls,
  completion path scoping, completion shell selection, and completion cache controls MUST remain
  available
- AND CLI proof runtime behavior MUST remain callable without requiring root command-plane
  composition
