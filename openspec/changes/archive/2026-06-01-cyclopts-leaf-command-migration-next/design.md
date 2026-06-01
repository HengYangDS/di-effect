# Design: Cyclopts Leaf Command Migration Next

---

## Decision

Migrate `repo.branch.audit-forbidden-remote` to `kind = "cyclopts_app"` while leaving the root
`di-effect` command plane Typer-backed.

This command is a suitable next pilot because it is a leaf command in the already-migrated branch
governance area, it has no nested command tree, and it audits local remote-tracking refs without
mutating branch refs. It still exercises enough surface area to matter: a report path option, a
remote filter, a `--strict/--no-strict` boolean pair, and the shared `--config`, `--config-section`,
and `--log-json` controls.

## Reuse

- `reuse=extend`: keep the existing Cyclopts runtime adapter and `cyclopts_app` command-plane
  binding.
- `reuse=extend`: use `prepare_cyclopts_callback_args(...)` for config/env defaults instead of
  inventing a Cyclopts-specific config parser.
- `reuse=extend`: keep `.config/tooling/repo/cli_framework.toml` as the only bounded pilot list.
- `reuse=extend`: keep CLI help contract and CLI smoke as the public command behavior proof.

## Boundary

This is not a global CLI framework migration. Cyclopts remains a bounded pilot and global
replacement remains gated by command inventory, help/completion/exit-code parity, and benchmark
evidence across supported Python minors.

The mutating `repo.branch.fast-forward` command remains Typer-backed in this batch because its
default behavior can push refs. It should only be migrated after the read-only branch-governance
leaves are stable.

## Proof

Closure requires:

- focused tests for the migrated command's Cyclopts callback, config defaults, and explicit CLI
  precedence,
- registry and CLI framework policy tests showing the command is a declared Cyclopts binding,
- `di-effect repo check cli framework`,
- `di-effect repo check cli config`,
- `di-effect repo check cli help-contract`,
- `di-effect repo check cli smoke` scoped to the migrated command source,
- OpenSpec validation and post-archive gates.
