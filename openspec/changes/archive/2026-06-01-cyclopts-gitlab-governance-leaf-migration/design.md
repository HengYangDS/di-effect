# Design: Cyclopts GitLab Governance Leaf Migration

---

## Decision

Migrate `repo.branch.gitlab-governance` to `kind = "cyclopts_app"` while keeping Typer as the active
root command-plane framework.

The command is a suitable next pilot because it is a read-only branch-governance validator. It
validates tracked policy, contributor documentation, and optional retained GitLab API observation
payloads; it does not mutate branch refs or GitLab settings. Its option shape also proves the
Cyclopts prepared-callback helper on multiple nullable path-like strings plus a strict closeout
boolean.

## Reuse

- `reuse=extend`: keep the existing Cyclopts runtime adapter and `cyclopts_app` command-plane
  binding.
- `reuse=extend`: use `prepare_cyclopts_callback_args(...)` so config/env defaults cannot override
  explicit CLI tokens.
- `reuse=extend`: keep `.config/tooling/repo/cli_framework.toml` as the only bounded pilot list.
- `reuse=extend`: keep CLI help contract and CLI smoke as the public command behavior proof.

## Boundary

This is not a global CLI framework migration. Cyclopts remains a bounded pilot until command
inventory, help/completion/exit-code parity, and benchmark evidence across Python 3.12, 3.13, and
3.14 exist.

`repo.branch.fast-forward` remains Typer-backed in this batch because its default behavior can push
refs. It should only be migrated after the read-only branch-governance leaves have stable evidence.

## Proof

Closure requires:

- focused tests for the migrated command's Cyclopts callback, config defaults, and explicit CLI
  precedence,
- registry and CLI framework policy tests proving the command is a declared Cyclopts binding,
- `di-effect repo check cli framework`,
- `di-effect repo check cli config`,
- `di-effect repo check cli help-contract`,
- `di-effect repo check cli smoke` scoped to the migrated command source,
- OpenSpec validation and post-archive gates.
