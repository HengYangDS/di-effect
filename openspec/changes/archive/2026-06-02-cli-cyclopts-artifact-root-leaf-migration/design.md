# Design: CLI Cyclopts Artifact Root Leaf Migration

---

## Decision

Migrate `repo.check.artifacts.root` to `kind = "cyclopts_app"` while keeping Typer as the active
root command-plane framework.

The command remains owned by `di_effect_tooling.repo.policy.checks.cli.artifacts.root`. The
migration replaces only the CLI app declaration and public command-plane binding. The existing
root-artifact policy helpers, issue rendering, transient cleanup, and tracked-under-ignored behavior
remain in place.

## Reuse

- `reuse=extend`: use the existing `cyclopts_app_main(...)` command-plane adapter.
- `reuse=extend`: use the governed Cyclopts prepared-callback helper for shared `--config`,
  `--config-section`, and `--log-json` controls.
- `reuse=extend`: keep `.config/tooling/repo/cli_framework.toml` as the bounded pilot list.
- `reuse=extend`: keep the command registry as the public command binding authority.
- `reuse=extend`: keep the existing artifact-root module as the behavioral authority.

## Boundary

This is not a global CLI framework replacement. Cyclopts remains a bounded leaf-command pilot until
the repository has command inventory parity, help and exit-code parity, shell completion parity, and
benchmark evidence across the supported Python minor lanes.

`repo.check.artifacts.root` is not a purely read-only check: it already auto-unstages volatile host
chat handoff artifacts from the index while leaving local files on disk. The migration preserves
that explicit existing behavior rather than reclassifying the command as read-only.

## Proof

Closure requires:

- focused tests proving `repo.check.artifacts.root` is a declared Cyclopts pilot binding,
- CLI framework policy tests proving the pilot list and registry kind stay synchronized,
- CLI config tests proving the migrated module uses the governed Cyclopts prepared-callback helper,
- refreshed CLI help contract for the intentional public help-option shape,
- behavior smoke for `di-effect repo check artifacts root`,
- `di-effect repo check cli framework`,
- `di-effect repo check cli config`,
- `di-effect repo check cli help-contract`,
- `di-effect repo check cli smoke`,
- OpenSpec validation and post-archive gates.
