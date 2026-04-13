# Delta for proof-lane-execution

______________________________________________________________________

## ADDED Requirements

### Requirement: CLI Proof Discovery Uses Canonical App Entry Roots

CLI proof and artifact-generation surfaces MUST resolve package-owned application entrypoints and
doctor command roots through one shared inventory contract instead of treating helper modules as
standalone CLI apps.

#### Scenario: changed-only CLI targeting excludes helper modules from standalone app scope

- GIVEN a changed-only proof or artifact run touches helper modules inside a governed CLI package
- WHEN CLI target planning resolves the owning app surfaces
- THEN it MUST map those helper paths back to the canonical package-owned entrypoint
- AND it MUST NOT schedule the helper module itself as a standalone smoke or completion target

#### Scenario: doctor helpers resolve through the canonical doctor entry

- GIVEN completion generation, CLI smoke, or inventory synchronization needs the doctor command for
  a package-owned CLI app
- WHEN the source tree contains helper modules beneath the doctor package
- THEN the proof surface MUST resolve the canonical doctor entry root
- AND inventory, smoke, and completion output MUST stay aligned on that one command surface

### Requirement: Governed Typer Conversions Preserve Shared CLI Config Semantics

Governed Typer-based script entrypoints used by proof surfaces MUST preserve the shared CLI config
contract after migration from ad hoc script CLIs.

#### Scenario: converted Typer scripts keep the shared config surface

- GIVEN a governed Typer-based script such as `install_requirements`, `manage_host_env`,
  `bootstrap_local_workspace`, or `sync_pycharm_sdk`
- WHEN proof surfaces render help, generate completions, run smoke checks, or compose the command
  through policy helpers
- THEN the script MUST continue to expose the shared `--config`, `--config-section`, and
  `--log-json` semantics
- AND the proof surface MUST compose without duplicate-option or mismatched-entrypoint failures
