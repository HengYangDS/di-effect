# Proposal: Cover Root Startup In Compat Scan

______________________________________________________________________

## Why

The default compat-import proof surface is intended to cover repository Python outside package
sources through tracked extra paths such as `conftest.py` and `sitecustomize.py`. After the repo
gained root startup helpers such as `repo_startup.py` and `repo_path_bootstrap.py`, the default
compat-import scan silently narrowed: newly added startup hooks were left outside the configured
extra-path surface even though the proof still claimed to cover all repository Python except the
docs Sphinx config.

______________________________________________________________________

## What Changes

In scope:

- add tracked root startup helpers such as `repo_startup.py` and `repo_path_bootstrap.py` to the
  default compat-import extra-path policy
- keep targeted compat-import policy proof aligned with the expanded default scan surface
- record the proof-lane expectation that tracked repo-root startup hooks stay inside compat-import
  scope

Out of scope:

- redesign compat-import rules, hint gating, or violation classes
- broaden compat-import coverage beyond tracked repo-root startup hooks
- change docs-only exclusions such as `docs/conf.py`

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=compat-import proof surfaces MUST include tracked repo-root
  startup hooks declared through the default extra-path policy so full-mode scans do not silently
  narrow; facet:lifecycle=validation; facet:surface=cli; facet:execution=host;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/compat_imports.toml`
  - `tests/unit/di_effect_tooling/test_compat_imports_policy.py`
  - `tests/unit/scripts/test_check_compat_imports.py`

- Interfaces, migrations, or operational risks:

  - `check_compat_imports` regains default coverage for tracked root startup helpers such as
    `repo_startup.py` and `repo_path_bootstrap.py`
  - targeted compat-import proof remains aligned with the configured default scan surface
