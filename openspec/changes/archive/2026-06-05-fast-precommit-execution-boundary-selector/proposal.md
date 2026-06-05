# Proposal: Fast Pre-Commit Execution Boundary Selector

---

## Why

The default hosted and local fast pre-commit lane runs `.pre-commit-fast.yaml`, but its
`check-execution-boundary` file selector drifted from the canonical full pre-commit config. The fast
selector still referenced the retired `.config/tooling/agents/git.unattended.toml` path and missed
the execution-boundary check implementation path, so changes to those policy surfaces could skip the
fast-lane execution-boundary check.

## What Changes

In scope:

- Align `.pre-commit-fast.yaml` `check-execution-boundary.files` with `.pre-commit-config.yaml`.
- Update GitHub CODEOWNERS and PR checklist text to the current
  `.config/tooling/control_plane/git.unattended.toml` path.
- Add a focused regression test that keeps the fast selector matched to the full lane.
- Wire hosted CI runtime policy to the tracked CI template shared-token contract so hosted policy
  and fast pre-commit entrypoints cannot drift silently.
- Align local justfile mypy quality recipes with the non-daemon mypy invocation used by canonical
  pre-commit and policy entrypoints.
- Keep full and fast pre-commit Ruff hook revisions aligned with the root dev-requirement Ruff pin.

Out of scope:

- Changing the execution-boundary checker itself.
- Moving heavy Python quality hooks into the fast pre-commit lane.
- Replacing the fast-lane/full-lane split.
- Changing mypy strictness or target-selection policy.
- Changing Ruff rule selection or upgrade policy.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=fast-precommit-execution-boundary-selector; reuse=extend;
  change=fast pre-commit execution-boundary selectors, hosted fast-lane entry tokens, and local mypy
  recipe flags and Ruff hook pins must stay aligned with canonical proof-lane policy surfaces;
  facet:surface=schema; facet:lifecycle=validation

## Impact

- Affected configuration:

  - `.pre-commit-fast.yaml`
  - `.github/CODEOWNERS`
  - `.github/pull_request_template.md`
  - `justfile`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/config/ci_runtime_policy.py
    ```

- Affected tests:

  - `tests/unit/di_effect_tooling/repo/config/test_layout_policy.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_runtime_policy.py`
  - `tests/unit/di_effect_tooling/repo/test_quality_entrypoints.py`
