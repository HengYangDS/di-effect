## MODIFIED Requirements

### Requirement: Kernel CLI Runtime Defers Framework Imports Outside CLI Paths

The repository kernel MUST defer `click`, `typer`, and `cyclopts` imports until CLI-only code paths
actually use those frameworks. Non-CLI runtime helpers exported from
`di_effect_tooling.cli.runtime` MUST remain importable without eagerly loading parser frameworks.
Retired `di_effect_tooling.cli.runtime_support` import paths MUST NOT remain active executable
surfaces.

#### Scenario: non-CLI helper import avoids eager framework loading

- GIVEN a repo-local validation or metadata helper imports `CLIError` or other non-CLI helpers from
  `di_effect_tooling.cli.runtime`
- WHEN that helper module is imported in a minimal environment
- THEN `click` and `typer` MUST not be imported eagerly
- AND the non-CLI helper import MUST remain available without CLI framework side effects

#### Scenario: CLI entrypoints still resolve framework APIs on first use

- GIVEN a CLI script imports `click` or `typer` from `di_effect_tooling.cli.runtime`
- WHEN the script constructs CLI commands or handles click-specific runtime exceptions
- THEN the runtime surface MUST resolve the real framework modules on first use
- AND existing CLI behavior MUST stay intact
