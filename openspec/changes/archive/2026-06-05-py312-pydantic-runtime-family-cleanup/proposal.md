# Proposal: py312-pydantic-runtime-family-cleanup

---

## Why

The optional Pydantic policy has one active runtime surface in the Python 3.12 epoch, but active
configuration and gates still called that surface `versioned-pydantic`. That name preserves the
retired Pydantic optional-family split as current policy identity even though the active artifact
family is `optional-pydantic{,-profile}` and the version rule is already expressed through a floor.

The cleanup should keep the real safety properties: Pydantic stays optional, the owner package keeps
using `model_validate`, requirements and locks stay on supported Pydantic major version 2, and
retired `optional-pydantic-versioned` / `optional-pydantic-versioned` split artifacts remain
forbidden.

---

## What Changes

In scope:

- Rename active optional Pydantic runtime family values from `versioned-pydantic` to `pydantic`.
- Make the CI runtime policy reject a split identity runtime family value.
- Keep Pydantic version safety expressed through the declared base floor and lock checks.
- Preserve negative guards for retired `optional-pydantic-versioned` / `optional-pydantic-versioned`
  artifacts.

Out of scope:

- Rewriting archived OpenSpec history or release records.
- Removing negative tests or forbidden split-artifact fixtures.
- Changing Pydantic optionality or promoting Pydantic into mandatory runtime dependencies.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=optional-pydantic-policy; reuse=extend; change=active optional
  Pydantic policy uses neutral current runtime-family naming while gates continue enforcing the
  Pydantic >=2 floor and retired split-artifact rejection

---

## Impact

- Affected code:

  - `.config/tooling/repo/optional_dependencies.toml`
  - `di_effect_tooling.repo.policy.checks.quality.optional_dependencies`
  - `di_effect_tooling.repo.policy.checks.surfaces.config.ci_runtime_policy`

- Validation:

  - optional dependency policy tests
  - CI runtime policy gate
  - OpenSpec validation
  - retired-term and residue checks
