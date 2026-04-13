# Proposal: Defer CLI Framework Imports

______________________________________________________________________

## Why

The repository kernel currently exposes `CLIError`, `run_app`, and shared CLI/runtime helpers from
`di_effect_tooling.cli.runtime`, but that module also imports `click` and `typer` eagerly at module
load time. As a result, non-CLI validation paths that only need stable error or reporting helpers
inherit an unnecessary hard dependency on CLI parser frameworks.

This violates the kernel's own minimal-surface goal. Repo checks and proof helpers should only pay
for CLI frameworks when they actually construct or execute CLI commands. Clean-room validation and
bootstrap paths should remain importable without dragging in parser packages first.

______________________________________________________________________

## What Changes

In scope:

- Make `di_effect_tooling.cli.runtime` defer `click` and `typer` imports until CLI-only paths touch
  them.
- Preserve the existing public runtime surface so CLI scripts still import `click`, `typer`,
  `CLIError`, and `run_app` from the same module.
- Add regression tests proving non-CLI package metadata/check paths load without eager CLI framework
  imports.
- Record the behavior under the `kernel` capability and note the runtime change in the unreleased
  changelog.

Out of scope:

- Replacing `click` or `typer` as the CLI framework stack.
- Rewriting every script entrypoint to stop importing `typer`.
- Broad environment bootstrap redesign outside this targeted dependency leak.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: change=repo kernel runtime MUST defer click and typer imports until CLI-only paths need
  them so non-CLI validation helpers stay importable in minimal environments;
  subject=cli-framework-loading; reuse=reuse; facet:lifecycle=runtime,validation;
  facet:surface=cli; facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/cli/runtime.py`
  - `tests/unit/di_effect_tooling/test_runtime.py`
  - `tests/unit/scripts/test_check_assembly_dependency_contracts.py`
  - `docs/operations/release/CHANGELOG.md`

- Interfaces, migrations, or operational risks:

  - CLI scripts keep the same import surface and continue requiring `click`/`typer` when they
    actually execute CLI construction paths.
  - Non-CLI repo checks and validation helpers stop importing parser frameworks as incidental
    transitive dependencies.
