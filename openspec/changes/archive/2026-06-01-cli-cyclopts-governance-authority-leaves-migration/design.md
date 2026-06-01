# Design: CLI Cyclopts Governance Authority Leaves Migration

---

## Decision

Migrate three read-only governance authority checks to `kind = "cyclopts_app"` while leaving Typer
as the root command-plane framework:

- `repo.check.governance.policy-registry`
- `repo.check.governance.principle-coverage`
- `repo.check.governance.principle-registry`

The policy registry command owns one optional positional path and no config/env default surface. The
principle checks share one implementation module, and that ownership should remain intact: the
module exposes separate Cyclopts app objects through `app_attr`, but it does not introduce public
wrapper modules or duplicate issue collection logic.

## Reuse

- `reuse=extend`: use the existing `cyclopts_app_main(...)` command-plane adapter.
- `reuse=extend`: keep `.config/tooling/repo/cli_framework.toml` as the only bounded pilot list.
- `reuse=extend`: keep the command registry as the binding authority for app attributes and public
  command paths.
- `reuse=extend`: reuse the existing issue collectors and policy metadata loaders.

## Boundary

This is not a root CLI framework replacement. Cyclopts remains a bounded leaf-command pilot until
inventory parity, help and exit-code parity, shell completion parity, and benchmark evidence prove a
global replacement across the supported Python minor lanes.

The migrated governance checks are read-only validators. They do not mutate repository state, push
refs, rewrite policy data, or add a second authority surface.

## Proof

Closure requires:

- focused tests proving the three registry entries are Cyclopts pilot bindings,
- CLI framework policy tests proving the pilot list and registry kinds stay synchronized,
- behavior checks for the migrated public commands,
- refreshed CLI help contract for the intentional public option surface change,
- `di-effect repo check cli framework`,
- `di-effect repo check cli config`,
- `di-effect repo check cli help-contract`,
- `di-effect repo check cli smoke`,
- OpenSpec validation and post-archive gates.
