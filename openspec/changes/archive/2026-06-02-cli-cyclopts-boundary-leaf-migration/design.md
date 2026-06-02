# Design: CLI Cyclopts Boundary Leaf Migration

---

## Boundary

This is a Cyclopts pilot expansion for two leaf commands in one semantic family. The root
`di-effect` command plane remains on the active Typer adapter, and command-plane delegation invokes
each migrated leaf through the existing `cyclopts_app` registry kind.

## Command Choice

The private import and private symbol access checks are suitable together because they share the
same governance boundary subject:

- both are package-boundary policy leaf commands;
- both expose bounded changed-scope/config/logging options;
- both already have focused behavior tests;
- neither command owns nested CLI composition or arbitrary passthrough arguments.

Keeping them together avoids another single-command pilot that proves little about semantic-family
repeatability, while still keeping the batch narrow enough for focused verification.

## Adapter Shape

Each module keeps its existing check runner and public helper functions. The Cyclopts callback is
the public CLI callback, prepares callback locals with `prepare_cyclopts_callback_args(...)`, and
delegates to the existing runner namespace shape.

`--changed-only`, `--base`, `--head`, `--config`, `--config-section`, and `--log-json` remain the
public option names. The explicit-option map preserves config-default precedence for the
changed-scope options.

## Proof

The proof surface is behavior-oriented:

- registry entries for both commands declare `kind = cyclopts_app`;
- the CLI framework authority lists both tool ids in `pilot_command_tool_ids`;
- CLI framework tests continue to reject undeclared Cyclopts registry entries and stale authority
  rows;
- focused command tests invoke `module.main([...])` through Cyclopts and verify parsed option values
  reach the existing check runners;
- CLI smoke/help/completion gates exercise the public command-plane delegation path.
