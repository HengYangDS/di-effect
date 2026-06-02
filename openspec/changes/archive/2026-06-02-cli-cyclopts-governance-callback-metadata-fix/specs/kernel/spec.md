## MODIFIED Requirements

### Requirement: Kernel CLI Runtime Defers Framework Imports Outside CLI Paths

The repository kernel MUST defer `click`, `typer`, and `cyclopts` imports until CLI-only code paths
actually use those frameworks. Non-CLI runtime helpers exported from
`di_effect_tooling.cli.runtime_support.runtime` MUST remain importable without eagerly loading
parser frameworks.

#### Scenario: cyclopts pilot callback metadata consumers follow active callbacks

- GIVEN a public command-plane leaf command is migrated to the Cyclopts pilot binding
- AND governance code needs to inspect callback option defaults for policy coverage
- WHEN the migrated module exposes a Cyclopts callback and a separate runtime API
- THEN metadata consumers MUST inspect the active CLI callback defaults rather than the runtime API
- AND missing callback parameters MUST become policy issues rather than unhandled reflection errors
