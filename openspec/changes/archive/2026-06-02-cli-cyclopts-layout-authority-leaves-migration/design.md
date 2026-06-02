# Design: CLI Cyclopts Layout Authority Leaves Migration

---

## Decision

Migrate four read-only layout authority checks to `kind = "cyclopts_app"` while leaving Typer as the
root command-plane framework:

- `repo.check.layout.repo-root`
- `repo.check.layout.root-pyproject`
- `repo.check.layout.tests`
- `repo.check.layout.var`

The layout checks share one implementation module. That ownership remains intact: the module exposes
separate Cyclopts app objects through `app_attr`, but it does not introduce public wrapper modules
or duplicate issue collection logic.

## Reuse

- `reuse=extend`: use the existing `cyclopts_app_main(...)` command-plane adapter.
- `reuse=extend`: keep `.config/tooling/repo/cli_framework.toml` as the only bounded pilot list.
- `reuse=extend`: keep the command registry as the binding authority for app attributes and public
  command paths.
- `reuse=extend`: reuse the existing `RootIssueCheck` declarations and layout surface issue
  collectors.

## Boundary

This is not a root CLI framework replacement. Cyclopts remains a bounded leaf-command pilot until
inventory parity, help and exit-code parity, shell completion parity, and benchmark evidence prove a
global replacement across the supported Python minor lanes.

The migrated layout checks are read-only validators. They do not mutate repository state, push refs,
rewrite layout policy data, or add a second authority surface.

## Proof

Closure requires:

- focused tests proving the four registry entries are Cyclopts pilot bindings,
- CLI framework policy tests proving the pilot list and registry kinds stay synchronized,
- behavior checks for the migrated public commands,
- refreshed CLI help contract for the intentional public option surface change,
- `di-effect repo check cli framework`,
- `di-effect repo check cli config`,
- `di-effect repo check cli help-contract`,
- `di-effect repo check cli smoke`,
- OpenSpec validation and post-archive gates.
