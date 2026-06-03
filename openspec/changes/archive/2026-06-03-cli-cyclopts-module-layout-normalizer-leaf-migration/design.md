# Design: CLI Cyclopts Module Layout Normalizer Leaf Migration

---

## Decision

Migrate `repo.normalize.module-layout` as one Cyclopts pilot leaf while keeping normalization
control helpers intact. The command remains a leaf binding: it exposes `app`, `run_command(...)`,
public `run(args)`, and `main = cyclopts_app_main(app)`.

## Behavior Preservation

- Positional path arguments remain positional. The Cyclopts parameter uses `name="*"` so the
  migration does not create a new `--paths` option surface.
- `--apply`, `--changed-only`, `--all`, `--base`, `--head`, `--rebuild`, and
  `--allow-large-migration` remain command-line options and continue feeding the existing runtime
  owner.
- `--all` and `--changed-only` remain mutually exclusive.
- Omitted scope still defaults to changed-scope normalization by preserving the
  `changed_only or not all_files` runtime rule.
- Direct positional paths keep the existing precedence over default changed-scope resolution.
- Full-repo apply without explicit paths continues to perform a dry-run first and refuses large
  migrations unless `--allow-large-migration` is set.
- Config and JSON log options remain command-plane options, but they stay command-plane plumbing;
  normalization behavior continues to live in the normalization runtime owner.
- The existing `_run_normalize_module_layout` and `_run_full_apply_with_drift_budget` helpers remain
  the owners for normalization behavior and drift protection.

## Proof Shape

- Registry proof: command-plane entry declares `kind = cyclopts_app`.
- Authority proof: `.config/tooling/repo/cli_framework.toml` lists the tool id in
  `pilot_command_tool_ids`.
- Entrypoint proof: focused unit tests invoke `main([...])` with positional paths and each migrated
  option family.
- Runtime proof: focused tests call public `run(args)` directly and keep existing safety tests for
  full-apply drift guards.
- Contract proof: CLI framework tests reject undeclared Cyclopts bindings and stale pilot entries.
- Help proof: the tracked CLI help contract is regenerated only for intentional framework-format
  drift.
- Command proof: actual command execution validates changed-scope apply and explicit path dry-run
  behavior through `di-effect repo normalize module-layout`.
