# Proposal: absorb-design-prep-package-data-dir-policy

---

## Why

The retained design-prep package-data policy contains one useful delta:
`forbidden_dir_names = ["docs"]`. It also removes current `forbidden_root_files` and
`forbidden_root_file_stems`, which would weaken the existing release-history package-root policy.
This change absorbs only the useful executable directory-name policy and keeps current root-file
constraints.

---

## What Changes

In scope:

- Add optional `forbidden_dir_names` support to package data-layout policy parsing.
- Add module-root scanning that reports tracked forbidden directory names, starting with `docs`.
- Update `.config/tooling/repo/package_data_layout.toml` with `forbidden_dir_names = ["docs"]`.
- Add focused tests for tracked and untracked forbidden directory behavior.
- Mark the retained package data-layout config path as absorbed.

Out of scope:

- Removing current release-history `forbidden_root_files` or `forbidden_root_file_stems`.
- Reworking package release-history policy.
- Resolving repo-root or repo-meta config-policy entries.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: subject=package-data-forbidden-dir-names; reuse=extend; change=package
  data-layout checks reject tracked forbidden directory names under package module roots;
  facet:lifecycle=runtime; facet:surface=config,package,tests

---

## Impact

- Affected code/config/tests:

  - `.config/tooling/repo/package_data_layout.toml`
  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/operations/closeout/design-prep-terminal-absorption.md`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/package/layout/policy.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/package/layout/payload/module_scan.py`
  - `tests/unit/di_effect_tooling/repo/package/layout/payload/test_module_scan.py`

- Interfaces, migrations, or operational risks:

  - Existing package-root release-history constraints remain.
  - Existing package payload checks gain one additional issue type when tracked module-root `docs/`
    directories appear.
