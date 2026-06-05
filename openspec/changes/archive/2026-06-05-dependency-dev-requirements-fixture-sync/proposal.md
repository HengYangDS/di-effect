# Proposal: Dependency Dev Requirements Fixture Sync

---

## Why

The Python 3.12+ dependency refresh updated the tracked dev requirements and lock projections, but
one unit-test fixture still asserted the previous `docformatter` pin and a removed transitive
dependency. Strict pre-push validation caught the drift before maintainer publication.

This change keeps the fixture aligned with the generated dependency truth while preserving the
existing Python 3.14 exclusion boundary for `docformatter`.

---

## What Changes

In scope:

- Update the dev-requirements unit fixture to expect the current locked `docformatter` version.
- Keep the fixture focused on the Python 3.14 exclusion marker and current lock contents.

Out of scope:

- Further dependency upgrades beyond the already refreshed Python 3.12+ dependency set.
- Changes to requirement generation, resolver policy, or Python 3.14 support.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=development-requirements-fixture-sync; reuse=extend; change=require
  dev-requirements fixtures to track generated requirements and lock projections after Python 3.12+
  tooling refreshes while preserving version-marker boundaries;
  facet:execution=python312-dev-requirements

---

## Impact

- Affected code/tests:

  - `tests/unit/di_effect_tooling/repo/test_dev_requirements.py`

- Interfaces, migrations, or operational risks:

  - No runtime interface or migration impact; the change updates proof fixtures only.
