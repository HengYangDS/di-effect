## MODIFIED Requirements

### Requirement: Kernel CLI Runtime Defers Framework Imports Outside CLI Paths

The repository kernel MUST defer `click`, `typer`, and `cyclopts` imports until CLI-only code paths
actually use those frameworks. Non-CLI runtime helpers exported from
`di_effect_tooling.cli.runtime_support.runtime` MUST remain importable without eagerly loading
parser frameworks.

#### Scenario: cyclopts pilot leaf command bindings are declared and behavior-proved

- GIVEN a public command-plane leaf command is migrated to the Cyclopts pilot binding
- WHEN the command registry declares the command as `cyclopts_app`
- THEN the command tool id MUST also be listed in the tracked CLI framework pilot authority
- AND the CLI framework check MUST reject undeclared `cyclopts_app` command-plane bindings
- AND focused tests MUST invoke the migrated command through its Cyclopts `main(...)` entrypoint
- AND the command runtime API MUST remain callable without requiring root command-plane composition
