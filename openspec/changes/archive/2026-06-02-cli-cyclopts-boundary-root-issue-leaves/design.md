# Design: CLI Cyclopts Boundary Root Issue Leaves

---

## Decision

Use the same concrete-module Cyclopts app pattern as the recent artifact and layout migrations: each
migrated module owns `app`, a default callback with the shared control options, and
`main = cyclopts_app_main(app)`. The callback projects locals through
`prepare_cyclopts_callback_args` and then delegates to the existing root issue-check behavior.

## Scope Boundary

The migration set is intentionally limited to no-argument boundary root issue checks:

- `execution`
- `generic-private-slabs`
- `require-callable`
- `text`

`execution-surface-private-access` stays callable in this batch because it accepts positional path
arguments. Migrating that surface should prove Cyclopts positional argument parity separately.

## Reuse Decision

- `reuse=extend`: extend the existing Cyclopts pilot ledger, registry kind, config contract, and
  help-contract proof.
- Do not create a wrapper module, alias shell, or second boundary authority.
- Keep issue collection, cache fingerprinting, and guidance hints in the existing package-owned
  collector surfaces.

## Proof Strategy

Focused proof must cover:

- each migrated registry entry resolves as `kind = "cyclopts_app"`;
- each tool id is declared in `.config/tooling/repo/cli_framework.toml`;
- each migrated module satisfies the Cyclopts config helper contract;
- callable-contract tests no longer treat migrated modules as `RootIssueCheck` surfaces;
- public help and smoke gates exercise the unchanged `di-effect repo check boundaries ...` paths.
