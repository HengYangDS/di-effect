# Design: CLI Cyclopts Leaf Migration

---

## Boundary

This is a pilot leaf migration, not a framework switch. The root `di-effect` command plane remains
composed by the current Typer adapter. The migrated command is invoked by the root adapter as a
`cyclopts_app` leaf through the existing command-plane delegation path.

## Command Choice

`repo.openspec.check.toolchain-probe` is a suitable pilot slice because it has:

- bounded options instead of arbitrary passthrough argv;
- existing runtime tests for report writing and summary emission;
- a stable public command registry path;
- OpenSpec tooling ownership that exercises a real governance command without touching root
  composition.

## Adapter Shape

The module keeps `run(args)` as the runtime API. The Cyclopts callback is named `run_command` and
only prepares callback locals through `prepare_cyclopts_callback_args(...)` before delegating to
`run(args)`. This keeps runtime behavior separate from CLI binding and avoids rewriting tested
business logic.

`--fail-fast` is modeled as the negative flag for `continue_on_failure`, preserving the previous
Typer pair semantics.

## Proof

The proof surface is intentionally local and behavior-oriented:

- command registry `kind` changes to `cyclopts_app`;
- CLI framework policy admits exactly that tool id as a declared pilot command;
- CLI framework tests enforce declared pilot parity;
- focused toolchain probe tests invoke `module.main([...])` through Cyclopts and verify parsed
  values reach the runtime report writer.
