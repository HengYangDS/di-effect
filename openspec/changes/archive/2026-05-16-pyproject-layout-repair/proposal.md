# Proposal: pyproject-layout-repair

---

## Why

The strict push proof exposed canonical pyproject layout drift in
`packages/di-effect-data/pyproject.toml`. The dependency set was correct, but the package formatter
expects internal dependency ordering to match the shared SSOT layout.

---

## What Changes

In scope:

- Regenerate the `di-effect-data` package pyproject through the canonical package pyproject
  formatter.
- Record the package-isolation requirement that package pyproject metadata must remain formatter
  aligned before push.

Out of scope:

- Changing dependency versions or dependency membership.
- Changing package build behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: subject=package-pyproject-layout; reuse=extend; change=Package pyproject
  metadata remains aligned with the canonical formatter before strict push proof can publish
  integration branches; facet:surface=cli; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `packages/di-effect-data/pyproject.toml`
  - `openspec/specs/package-isolation/spec.md`

- Interfaces, migrations, or operational risks:

  - No runtime dependency membership changes; this is an ordering-only metadata repair.
