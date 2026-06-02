# Design: CLI Cyclopts Worktree Safety Leaf Migration

---

## Boundary

This is a Cyclopts pilot expansion for three worktree safety leaf commands. The root `di-effect`
command plane remains on the active Typer adapter, and command-plane delegation invokes the migrated
leaves through the existing `cyclopts_app` registry kind.

## Command Choice

The selected commands form a coherent worktree safety family:

- `primary-branch` protects the primary checkout's integration-branch invariant;
- `primary-mutation` blocks tracked implementation commits from the primary checkout;
- `single-writer` protects a checkout root from concurrent local writer sessions.

Keeping these together proves a safety-critical semantic family without expanding into unrelated
layout, quality, or docs commands.

## Adapter Shape

Each module exposes a Cyclopts `app` and default `run_command(...)` callback. The callback prepares
runtime namespace data with `prepare_cyclopts_callback_args(...)` and delegates to a public
`run(args)` helper.

`primary-branch` preserves `--repair`, `--expected-branch`, `--config`, `--config-section`, and
`--log-json`. `primary-mutation` and `single-writer` preserve the shared config/logging options but
do not add new domain options. Process execution helpers keep explicit non-callback names so the
Cyclopts callback cannot shadow process runner imports.

## Proof

The proof surface is behavior-oriented:

- registry entries for all three commands declare `kind = cyclopts_app`;
- the CLI framework authority lists all three tool ids in `pilot_command_tool_ids`;
- CLI framework tests continue to reject undeclared Cyclopts registry entries and stale authority
  rows;
- CLI config tests require the Cyclopts config/logging preparation contract in all three modules;
- focused command tests invoke every migrated command through its Cyclopts `main(...)` entrypoint;
- actual command checks verify primary-branch, primary-mutation, and single-writer behavior from a
  linked task worktree;
- CLI smoke/help/completion gates exercise the public command-plane delegation path.
