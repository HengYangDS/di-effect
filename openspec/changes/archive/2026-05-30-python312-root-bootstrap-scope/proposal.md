# Proposal: Python 3.12 Root Bootstrap Scope Closure

---

## Why

The Python 3.12-native modernization contract now covers root bootstrap surfaces, but the lint
policy scope still omitted `repo_path_bootstrap.py`. That file is the direct bare-checkout command
bootstrap and still carried retired `typing.List` / `typing.Optional` forms. The result was an
OpenSpec-to-gate mismatch: `conftest.py` and `sitecustomize.py` were covered, while the root path
bootstrap surface could drift outside the same Ruff modernization lane.

---

## What Changes

In scope:

- Convert `repo_path_bootstrap.py` to Python 3.12-native annotations for the remaining retired
  typing forms.
- Add `repo_path_bootstrap.py` to the default Python quality Ruff scope.
- Add root bootstrap files to the strict Ruff audit scope so full/scheduled quality lanes cover the
  same startup surfaces.
- Lock the scope through the lint gate policy tests and clarify the OpenSpec scenario.

Out of scope:

- CLI framework migration.
- Dependency version upgrades.
- Pydantic optionality or model ownership changes.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=python312-native-modernization; reuse=extend; change=root path bootstrap
  joins the Python 3.12-native Ruff modernization scope; facet:surface=cli,schema;
  facet:lifecycle=validation

---

## Impact

- Affected code/config:

  - `repo_path_bootstrap.py`
  - `.config/tooling/repo/lint_gates.toml`
  - `tests/unit/di_effect_tooling/test_lint_gate_policy.py`

- Affected spec:

  - `openspec/specs/proof-baseline/spec.md`
