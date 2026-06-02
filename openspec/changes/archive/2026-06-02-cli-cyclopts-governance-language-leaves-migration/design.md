# Design: CLI Cyclopts Governance Language Leaves Migration

---

## Decision

Migrate five read-only governance language residue checks to `kind = "cyclopts_app"` while keeping
Typer as the root command-plane framework:

- `repo.check.governance.ai-signature-residue`
- `repo.check.governance.phase-selector-residue`
- `repo.check.governance.retired-terms`
- `repo.check.governance.stage-markers`
- `repo.check.governance.work-tracking-convergence`

Each command remains owned by its existing module. The migration adds Cyclopts app declarations and
uses the existing command-plane adapter; it does not create wrapper modules, forwarding shells, or a
second governance-language authority.

## Reuse

- `reuse=extend`: use the existing `cyclopts_app_main(...)` command-plane adapter.
- `reuse=extend`: keep `.config/tooling/repo/cli_framework.toml` as the only bounded pilot list.
- `reuse=extend`: keep the command registry as the binding authority for public command paths.
- `reuse=extend`: keep the existing issue collectors and policy metadata as the behavioral
  authority.

## Boundary

This is not a global CLI framework replacement. Cyclopts remains a bounded leaf-command pilot until
the repository has command inventory parity, help and exit-code parity, shell completion parity, and
benchmark evidence across the supported Python minor lanes.

The migrated governance language checks are read-only validators. They do not mutate repository
state, rewrite policy metadata, push refs, or change the active governance terminology itself.

## Proof

Closure requires:

- focused tests proving the five registry entries are Cyclopts pilot bindings,
- CLI framework policy tests proving the pilot list and registry kinds stay synchronized,
- behavior checks for the migrated public commands,
- refreshed CLI help contract for the intentional public option surface change,
- `di-effect repo check cli framework`,
- `di-effect repo check cli config`,
- `di-effect repo check cli help-contract`,
- `di-effect repo check cli smoke`,
- OpenSpec validation and post-archive gates.
