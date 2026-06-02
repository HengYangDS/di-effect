# Design: CLI Cyclopts Diff Coverage Leaf Migration

---

## Decision

Migrate `repo.check.quality.diff-coverage` as a single Cyclopts pilot leaf while keeping the
existing diff and coverage implementation intact. The command remains a leaf binding: it exposes
`app`, `run_command(...)`, and `main = cyclopts_app_main(app)`.

## Behavior Preservation

- Option names stay unchanged: `--coverage-json`, `--base`, `--head`, `--fail-under`, and
  `--show-missing`.
- Config and JSON logging option parsing uses the shared Cyclopts callback argument adapter.
- The existing `_run_diff_coverage_check` and lower helpers remain the runtime owner for git diff,
  coverage report loading, threshold evaluation, and report rendering.
- The migrated command remains callable as a runtime leaf without requiring root command-plane
  composition.

## Proof Shape

- Registry proof: command-plane entry declares `kind = cyclopts_app`.
- Authority proof: `.config/tooling/repo/cli_framework.toml` lists the tool id in
  `pilot_command_tool_ids`.
- Entrypoint proof: focused unit test invokes `main([...])` through the Cyclopts command boundary.
- Contract proof: CLI framework tests reject undeclared Cyclopts bindings and stale pilot entries.
- Runtime proof: actual command execution validates the command still handles missing coverage JSON
  and exits with the expected policy error code.
