# Design: CLI Cyclopts Governance Leaf Migration

---

## Boundary

This is a Cyclopts pilot expansion for two governance policy leaf commands. The root `di-effect`
command plane remains on the active Typer adapter, and command-plane delegation continues to invoke
each migrated leaf through the existing `cyclopts_app` registry kind.

## Command Choice

`public-api-registry` and `residue-boundary` form a small governance policy boundary slice:

- both are public `repo check governance ...` leaf commands;
- both protect repository governance surfaces from legacy public API or residue drift;
- both have existing helper-level behavior tests;
- neither owns nested CLI composition or arbitrary passthrough arguments.

Keeping them together proves another semantic-family migration without expanding into unrelated
governance callable checks.

## Adapter Shape

Each module keeps its existing runtime runner. The Cyclopts callback prepares callback locals with
`prepare_cyclopts_callback_args(...)` and delegates to a public `run(args)` helper that preserves
the namespace shape used by focused tests and policy callers.

`public-api-registry` preserves `--policy`, `--config`, `--config-section`, and `--log-json`.
`residue-boundary` preserves `--changed-only`, `--full-scope`, `--base`, `--head`,
`--include-tests`, `--exclude-tests`, `--config`, `--config-section`, and `--log-json`. The
explicit-option maps include both positive and negative boolean spellings so config-default
precedence remains stable.

## Proof

The proof surface is behavior-oriented:

- registry entries for both commands declare `kind = cyclopts_app`;
- the CLI framework authority lists both tool ids in `pilot_command_tool_ids`;
- CLI framework tests continue to reject undeclared Cyclopts registry entries and stale authority
  rows;
- CLI config tests require the Cyclopts config/logging preparation contract in both modules;
- focused command tests invoke `module.main([...])` through Cyclopts and verify parsed option values
  reach the existing check runners;
- CLI smoke/help/completion gates exercise the public command-plane delegation path.
