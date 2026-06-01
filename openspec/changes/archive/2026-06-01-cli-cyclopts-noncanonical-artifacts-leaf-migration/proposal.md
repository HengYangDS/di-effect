# Proposal: CLI Cyclopts Noncanonical Artifacts Leaf Migration

---

## Why

The Cyclopts pilot already covers branch governance, changed-scope projection, and one artifact
policy leaf. The next useful proof is the sibling noncanonical-artifact-path check because it keeps
the same read-only repository-check boundary while adding fingerprint/cache-backed issue reporting.

`repo.check.artifacts.noncanonical` is a bounded candidate: it scans docs, emits the existing
noncanonical artifact-path findings, and participates in the normal command-plane proof gates
without adding domain-specific options or mutating repository state.

## What Changes

In scope:

- Add `repo.check.artifacts.noncanonical` to the bounded Cyclopts pilot command set.
- Convert `di_effect_tooling.repo.policy.checks.cli.artifacts.noncanonical` from the prepared Typer
  entrypoint helper to a Cyclopts app.
- Preserve the command's docs-only scan behavior, fingerprint/cache controls, and shared
  config/log-json option surface.
- Update command registry, help contract, and focused pilot tests.

Out of scope:

- Global Typer-to-Cyclopts replacement.
- Migrating mutating artifact, worktree, or branch commands.
- Changing noncanonical artifact-path marker policy or cache semantics.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-noncanonical-artifacts-policy-leaf; reuse=extend; change=the
  bounded Cyclopts pilot may include the read-only `repo.check.artifacts.noncanonical` policy-check
  command, and command-plane proof gates must preserve registry binding, help output,
  config/log-json controls, fingerprint/cache behavior, and noncanonical artifact-path findings;
  facet:surface=cli; facet:lifecycle=validation

## Impact

- CLI policy and registry:

  - `.config/tooling/repo/cli_framework.toml`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `resources/locks/cli-help-contract.lock.json`

- Runtime implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts/noncanonical.py
    ```

- Tests:

  - `tests/unit/di_effect_tooling/repo/test_noncanonical_artifact_paths_policy.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`
