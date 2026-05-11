# Proposal: Synchronize Archive Naming and Resolve CI Regressions

## Why

The repository suffered from inconsistent directory naming for historical documents (mixing
'archive' and 'archives') and several unit test regressions following the Tao System Kernel
convergence. Standardizing this improves repository hygiene and ensures a reliable CI/CD baseline
for all agents.

---

---

## What Changes

- Physical renaming of all 'archives/' directories to 'archive/'.
- Logical synchronization of internal packages and check policies to use the singular 'archive'
  term.
- Fixes for bootstrap and environment management scripts to resolve regressions introduced by
  previous refactors.
- Refactoring of core modules (env_management, doc_naming_policy, resource_tool) to comply with
  module layout policies (size and structure).

---

---

## Background

The repository had inconsistent naming for historical documents ('archive' vs 'archives') and
several unit test regressions introduced during the Tao System Kernel convergence.

---

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: change=standardized archive naming (singular) and CI regression recovery;
  subject=governance-hygiene; reuse=extend; facet:surface=cli; facet:lifecycle=validation;
  facet:execution=host

---

---

## Scope

- Rename all 'archives' directories to 'archive'.
- Update all code logic and policy attributes to use 'archive' (singular).
- Synchronize all unit tests to match the new naming convention.
- Fix unit test failures and bootstrap regressions in `env_management`, `env_contract`, and various
  run-scripts.

---

---

## Success Criteria

- No 'archives' (plural) directories remain in the repository.
- All unit tests pass locally.
- Policy gates pass (including metadata alignment).
