# Proposal: Remove Python Package Metadata Upper Bounds

---

## Why

The repository runtime contract is a Python 3.12 floor with an explicitly verified 3.12/3.13/3.14
matrix. Packaging metadata encodes the temporary matrix maximum as \<3.15, which turns
verification evidence into a support ceiling and prevents compatible future Python releases from
being admitted by metadata.

Project metadata must state only its durable lower bound. The governed matrix remains evidence for
the set verified on 2026-07-13; it is not a package support upper bound.

---

## What Changes

In scope:

- Change root and all workspace package requires-python declarations to >=3.12.
- Reject any root or package requires-python upper bound in Python epoch readiness.
- Preserve tool.di_effect.python.max = "3.14" as the verification-matrix maximum proven on
  2026-07-13.
- Remove root development-requirement group markers that impose the obsolete repository-wide Python
  3.15 ceiling, while retaining dependency-specific markers backed by an active runtime restriction,
  then regenerate the requirements projection through its canonical command.
- Prove the declared support floor with focused readiness/requirements tests and the 3.12/3.13/3.14
  matrix executed on 2026-07-13.

Out of scope:

- Claiming support for a Python interpreter outside the 2026-07-13 verification matrix without a
  new matrix lane.
- Removing dependency-specific markers whose upstream compatibility evidence requires them.
- Changing the command-plane default Python 3.12 runtime or remote CI/publication behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- runtime-readiness: subject=python-package-metadata-support-boundary; reuse=extend; change=package
  metadata declares the durable Python 3.12 floor without an upper bound while the policy maximum
  remains recorded verification evidence; facet:lifecycle=validation; facet:surface=schema;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - pyproject.toml
  - packages/\*/pyproject.toml
  - packages/di-effect-governance/src/di_effect_governance/epoch/python312.py
  - tests/unit/di_effect_governance/test_python312_epoch.py
  - tests/unit/di_effect_tooling/repo/test_dev_requirements.py

- Interfaces, migrations, or operational risks:

  - Generated requirements are regenerated from root metadata; no generated file is edited by hand.
  - The verification matrix executed on 2026-07-13 covers Python 3.12/3.13/3.14; another
    interpreter requires a governed matrix expansion.
