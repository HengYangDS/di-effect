# Design: CLI Cyclopts Backup Residue Leaf Migration

---

## Decision

Migrate `repo.check.artifacts.backup-residue` to `kind = "cyclopts_app"` while Typer remains the
active root command-plane framework.

The command remains owned by `di_effect_tooling.repo.policy.checks.cli.artifacts.backup_residue`.
The migration changes only the CLI app declaration and public command-plane binding. Existing backup
artifact detection, runtime-residue cleanup, disposable `var/` cleanup, and git-stash residue
reporting stay in the same module.

## Reuse

- `reuse=extend`: use the existing `cyclopts_app_main(...)` command-plane adapter.
- `reuse=extend`: use the governed Cyclopts prepared-callback helper for shared `--config`,
  `--config-section`, and `--log-json` controls.
- `reuse=extend`: keep `.config/tooling/repo/cli_framework.toml` as the bounded pilot list.
- `reuse=extend`: keep the command registry as the public command binding authority.
- `reuse=extend`: keep the existing backup-residue module as the behavioral authority.

## Boundary

This is not a global CLI framework replacement. Cyclopts remains a bounded leaf-command pilot until
the repository has command inventory parity, help and exit-code parity, shell completion parity, and
benchmark evidence across the supported Python minor lanes.

`repo.check.artifacts.backup-residue` performs cleanup for runtime residue and disposable `var/`
state as part of its existing check behavior. The migration preserves that cleanup contract instead
of reclassifying the command as a pure read-only scanner.

## Proof

Closure requires:

- focused tests proving `repo.check.artifacts.backup-residue` is a declared Cyclopts pilot binding,
- CLI framework policy tests proving the pilot list and registry kind stay synchronized,
- CLI config tests proving the migrated module uses the governed Cyclopts prepared-callback helper,
- root-issue contract tests proving the command remains covered by the root-issue check suite,
- refreshed CLI help contract for the intentional public help-option shape,
- behavior smoke for `di-effect repo check artifacts backup-residue`,
- `di-effect repo check cli framework`,
- `di-effect repo check cli config`,
- `di-effect repo check cli help-contract`,
- `di-effect repo check cli smoke`,
- OpenSpec validation and post-archive gates.
