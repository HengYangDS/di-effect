# Design: CLI Cyclopts Exception Budget Leaf Migration

---

## Boundary

This is a single-leaf Cyclopts pilot expansion for the governance exception-budget check. The root
`di-effect` command plane remains on the active Typer adapter, and command-plane delegation invokes
the migrated leaf through the existing `cyclopts_app` registry kind.

## Command Choice

`exception-budget` is a governance-policy enforcement leaf:

- it protects exception, baseline, and allowlist surfaces from unreviewed growth;
- it has existing helper-level diff parsing coverage;
- it owns no nested command composition;
- it shares the same command-plane family as the already migrated governance policy leaves.

Migrating it now closes another concrete governance-policy gap without widening the task into a
global CLI framework replacement.

## Adapter Shape

The module exposes a Cyclopts `app` and default `run_command(...)` callback. The callback prepares
runtime namespace data with `prepare_cyclopts_callback_args(...)` and delegates to `run(args)`,
which remains the public runtime API used by direct policy callers and tests.

The callback preserves `--policy`, `--base`, `--head`, `--allow-increase`, `--config`,
`--config-section`, and `--log-json`. The explicit-option map covers the exception-budget-specific
options so config-default precedence remains observable by the shared CLI config checker.

## Proof

The proof surface is behavior-oriented:

- the command registry declares `repo.check.governance.exception-budget` as `cyclopts_app`;
- the CLI framework authority lists the tool id in `pilot_command_tool_ids`;
- CLI framework tests continue to reject undeclared Cyclopts registry entries and stale authority
  rows;
- CLI config tests require the Cyclopts config/logging preparation contract in the migrated module;
- focused command tests invoke `module.main([...])` through Cyclopts and verify parsed option values
  reach the runtime API;
- CLI smoke/help/completion gates exercise the public command-plane delegation path.
