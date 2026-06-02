# Design: CLI Cyclopts Quality BOM Leaf Migration

---

## Decision

Migrate `repo.check.quality.bom` as a single Cyclopts pilot leaf while keeping the existing scanner
and cache implementation intact. The command remains a leaf binding: it exposes `app`,
`run_command(...)`, public `run(args)`, and `main = cyclopts_app_main(app)`.

## Behavior Preservation

- Positional path arguments remain positional. The Cyclopts parameter uses `name="*"` so the
  migration does not create a new `--paths` option surface.
- `--targets-file` remains supported and is applied through the same `apply_scoped_target_strings`
  helper used by the Typer binding.
- Direct positional paths take precedence over config/env defaults by restoring the parsed
  positional tuple after config defaults are applied when the user supplied paths.
- The existing `_run_bom_check` and lower scanner helpers remain the runtime owner for BOM and
  CRLF/CR behavior.

## Proof Shape

- Registry proof: command-plane entry declares `kind = cyclopts_app`.
- Authority proof: `.config/tooling/repo/cli_framework.toml` lists the tool id in
  `pilot_command_tool_ids`.
- Entrypoint proof: focused unit test invokes `main([...])` with multiple positional paths and
  `--targets-file`.
- Contract proof: CLI framework tests reject undeclared Cyclopts bindings and stale pilot entries.
- Runtime proof: actual command execution validates the command still scans repository text.
