# Design: Cyclopts Pilot Leaf Expansion

---

## Decision

Extend the existing Cyclopts pilot by migrating `repo.branch.gitlab-admin` from a Typer app binding
to a `cyclopts_app` binding.

This command is a suitable second pilot because it is a leaf command, has no nested subcommands, and
does not mutate repository state unless an explicit output path is requested. The command stays
behind the same public `di-effect repo branch gitlab-admin` command-plane path.

Because `repo.branch.gitlab-admin` exposes business options as well as `--config`,
`--config-section`, and `--log-json`, the migration also extends the shared Cyclopts runtime adapter
with a prepared-callback helper. The helper preserves Typer-era config/env precedence by applying
file/env defaults only to keys that were not explicitly present in Cyclopts argv tokens.

## Reuse

- `reuse=extend`: keep the existing Cyclopts runtime adapter under
  `di_effect_tooling.cli.runtime_support.frameworks.cyclopts`.
- `reuse=extend`: reuse the existing CLI config application logic through
  `apply_config_defaults(...)` rather than creating a Cyclopts-only config parser.
- `reuse=extend`: keep the existing command-plane registry binding model and set the command kind to
  `cyclopts_app`.
- `reuse=extend`: keep the existing CLI framework policy checker that rejects undeclared Cyclopts
  bindings.
- `reuse=extend`: keep CLI config wiring policy as the checker-owned guard for command config
  precedence, adding a Cyclopts prepared-callback contract instead of a parallel authority.

## Boundary

The root `di-effect` command plane remains Typer-backed for this batch. Cyclopts remains a bounded
leaf-command pilot and a benchmark-gated global candidate. The migration does not create a new
public executable, wrapper, or alias.

## Proof

Closure requires:

- focused unit tests for policy and registry agreement,
- focused unit tests proving Cyclopts config defaults and explicit CLI override precedence,
- `di-effect repo check cli framework`,
- `di-effect repo check cli config`,
- `di-effect repo check cli help-contract`,
- a focused `di-effect repo check cli smoke` run for the migrated command source,
- OpenSpec validation and archive closeout gates.
