# Proposal: CLI Cyclopts JSON Rendering Leaf Migration

---

## Why

The CLI framework policy keeps Typer as the active global framework while Cyclopts is proven through
bounded leaf-command pilots. `repo.check.quality.json-rendering` is a read-only quality gate with a
small scoped-check surface, existing fingerprint cache behavior, and direct policy coverage, but it
still binds through the older callable facade.

This leaves a frequently used policy check outside the Cyclopts pilot proof set even though adjacent
quality and layout leaves already prove the Cyclopts command-plane binding. Migrating this one leaf
continues the bounded pilot without changing the global CLI framework decision.

## What Changes

In scope:

- Convert `repo.check.quality.json-rendering` to a Cyclopts app binding.
- Preserve positional scoped paths.
- Preserve `--changed-only`, `--base`, `--head`, and `--targets-file` behavior.
- Preserve fingerprint cache, repo-state cache, issue rendering, hint text, and collector ownership.
- Preserve command-plane `--config`, `--config-section`, and `--log-json` controls.
- Register the command-plane tool id as `cyclopts_app`.
- Add the tool id to the tracked Cyclopts pilot authority.
- Add focused entrypoint, config-contract, registry, framework-policy, and behavior tests.
- Execute the actual command after migration.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Changing JSON-rendering scan policy, allow lists, AST rules, cache keys, or report semantics.
- Changing command-plane root composition.
- Migrating unrelated scoped issue checks.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-json-rendering-leaf; reuse=extend; change=the bounded
  Cyclopts pilot may include the read-only JSON-rendering quality check when registry binding, pilot
  authority, config/log-json controls, scoped-target behavior, fingerprint cache behavior, help
  contract, and smoke execution all agree.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/rendering/json.py`

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/rendering/test_json.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
