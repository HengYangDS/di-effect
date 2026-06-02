# Design: CLI Cyclopts Boundary Path Leaf

---

## Decision

Use the existing concrete-module Cyclopts app pattern, but keep the semantic root issue-check object
as `_CHECK`. `main` becomes `cyclopts_app_main(app)`, and the app callback delegates to
`_CHECK.run(argv=paths, usage=CHECK_USAGE)` so the existing `RootIssueCheck` reporting, root
resolution, and path argument handling remain the behavioral authority.

## Positional Path Boundary

`PATH ...` is a command-line scope selector, not a config/env default. The callback parses it as a
Cyclopts positional tuple and calls `prepare_cyclopts_callback_args(..., ignore=('paths',))` so
shared `--config`, `--config-section`, and `--log-json` controls remain governed without allowing
config files or env defaults to rewrite the selected scan paths.

## Reuse Decision

- `reuse=extend`: extend the existing Cyclopts pilot ledger, registry kind, config contract,
  help-contract proof, and root issue-check contract tests.
- Do not add a wrapper module, alias shell, or parallel boundary authority.
- Keep issue collection in
  `di_effect_tooling.repo.policy.checks.surfaces.boundaries.execution_surface_private_access`.

## Proof Strategy

Focused proof must cover:

- the command registry resolves the tool as `kind = "cyclopts_app"`;
- `.config/tooling/repo/cli_framework.toml` declares the command id as a bounded pilot;
- the module satisfies the governed Cyclopts config helper contract;
- the root issue-check protocol continues to test `_CHECK`;
- a focused callback test proves multiple positional paths reach `_CHECK`;
- public help and smoke gates exercise the unchanged command path.
