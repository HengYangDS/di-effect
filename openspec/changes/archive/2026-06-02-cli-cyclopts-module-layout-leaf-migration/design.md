# Design: CLI Cyclopts Module Layout Leaf Migration

---

## Decision

Migrate `repo.check.layout.module-layout` as one Cyclopts pilot leaf while keeping the existing
module-layout runtime intact. The command remains a leaf binding: it exposes `app`,
`run_command(...)`, public `run(args)`, and `main = cyclopts_app_main(app)`.

## Behavior Preservation

- Positional path arguments remain positional. The Cyclopts parameter uses `name="*"` so the
  migration does not create a new `--paths` option surface.
- `--changed-only`, `--base`, and `--head` remain command-line options and continue feeding the
  existing changed-scope target resolver.
- `--cache` and `--no-cache` retain the existing tri-state behavior: omitted means defer to the
  runtime cache resolver, `--cache` enables cache, and `--no-cache` disables cache.
- `--cache-path` remains a string option passed through to the existing cache path resolver.
- Direct positional paths take precedence over config/env defaults by restoring the parsed
  positional tuple after config defaults are applied when the user supplied paths.
- The existing `_run_module_layout_check` remains the runtime owner for module-layout schema
  loading, full-scan fallback, target resolution, fingerprint cache handling, and report behavior.

## Proof Shape

- Registry proof: command-plane entry declares `kind = cyclopts_app`.
- Authority proof: `.config/tooling/repo/cli_framework.toml` lists the tool id in
  `pilot_command_tool_ids`.
- Entrypoint proof: focused unit test invokes `main([...])` with changed-scope/cache flags and
  multiple positional paths.
- Contract proof: CLI framework tests reject undeclared Cyclopts bindings and stale pilot entries.
- Runtime proof: focused tests call public `run(args)` directly for default full-scan fallback,
  changed-only, explicit target, cache, schema-error, and finding behavior.
- Command proof: actual command execution validates explicit path scope through
  `di-effect repo check layout module-layout <path> --no-cache`.
