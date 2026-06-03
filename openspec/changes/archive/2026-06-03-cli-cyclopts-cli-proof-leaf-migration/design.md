# Design: CLI Cyclopts CLI Proof Leaf Migration

---

## Decision

Migrate the CLI proof leaves as one bounded Cyclopts pilot family:

- `repo.check.cli.help-contract`
- `repo.check.cli.smoke`
- `repo.check.cli.completions`

Each migrated module remains a leaf binding and exposes `app`, `run_command(...)`, public
`run(args)` where the module already benefits from a direct runtime API, and
`main = cyclopts_app_main(app)`.

## Behavior Preservation

- Help-contract still builds the full CLI inventory, extracts help semantics, compares the tracked
  lock, and rewrites the lock only when `--write` is present.
- Help-contract `--lock-path`, `--jobs`, and `--timeout` remain available and feed the existing
  runtime owner.
- Smoke positional path arguments remain positional. The Cyclopts parameter uses `name="*"` so the
  migration does not create a new `--paths` option surface.
- Smoke keeps `--version/--no-version` as the same explicit positive/negative option pair.
- Smoke keeps `--cache` / `--no-cache` and `--cache-path` as cache controls over the existing smoke
  cache owner.
- Completions positional path arguments remain positional and keep the same scoped-source meaning.
- Completions keeps repeated `--shell` values and cache controls.
- Config and JSON log options remain command-plane plumbing; proof command behavior continues to
  live in the existing runtime owners.
- The command registry is the public command-plane authority; migrated modules do not add wrapper
  commands, aliases, or root-command bypasses.

## Proof Shape

- Registry proof: all three command-plane entries declare `kind = cyclopts_app`.
- Authority proof: `.config/tooling/repo/cli_framework.toml` lists all three tool ids in
  `pilot_command_tool_ids`.
- Entrypoint proof: focused unit tests invoke each migrated command through its Cyclopts
  `main([...])` entrypoint.
- Contract proof: CLI framework tests reject undeclared Cyclopts bindings and stale pilot entries.
- Help proof: the tracked CLI help contract is regenerated only for intentional framework-format
  drift.
- Command proof: actual command execution validates help-contract, smoke, and completions through
  `di-effect repo check cli ...`.
- Closure proof: focused tests, docs/OpenSpec gates, skill gates, changed-scope policy, pre-push
  policy, and remote GitLab pipelines all pass.

## Risk Controls

- The three commands are proof infrastructure, so each migration is isolated to CLI binding and
  option projection.
- Runtime functions remain the semantic owners; business logic is not refactored during migration.
- Tests capture both Cyclopts parsing and direct runtime behavior before command execution gates
  run.
- The help lock and smoke checks are run after registry changes so recursive proof drift is caught
  early.
