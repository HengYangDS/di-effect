# Design: harden-test-support-module-layout-governance

---

## Context

Module-layout governance already distinguishes library, entrypoint, pytest-plugin, and ordinary test
contexts. It did not distinguish proof-shared test support modules whose paths start with `_`, so
`tests/_allure.py` could expose public helpers from a private section without failing the layout
proof.

The fix crosses schema targeting, normalizer classification, changed-scope policy, and
documentation. It should stay inside the existing module-layout proof lane instead of creating a
second checker.

---

## Goals / Non-Goals

**Goals:**

- Resolve underscore test support modules through a dedicated `test_support` context.
- Keep package-boundary `__init__.py` files on the existing boundary-only context.
- Make normalizer rebuild output stable with ruff-owned import grouping and top-level definition
  spacing.
- Ensure module-layout policy/tooling changes trigger full layout scans even from changed-only
  policy mode.

**Non-Goals:**

- Change ordinary `tests/**/test_*.py` proof semantics.
- Introduce alias shells or compatibility wrappers.
- Clean up unrelated large worktree drift.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change artifacts under `openspec/changes/`.
  - Live proof contract under `openspec/specs/proof-baseline/spec.md`.

- Repo-local extensions retained:

  - Module-layout schema and normalizer policy under `rules/lint/` and
    `packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/`.
  - Policy step-builder changed-scope rules under
    `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/`.

- Rejected parallel workflow:

  - A separate test-helper checker was rejected because module-layout already owns section
    vocabulary, target context resolution, and normalizer fixed-point checks.

---

## Decisions

- Extend `proof-baseline` rather than create a new capability: the invariant is still a baseline
  proof-gate behavior for module-layout validation.
- Add `test_support` as a schema context instead of path-specific exceptions: the context carries
  reusable section order, helper privacy, and normalizer classification.
- Keep `tests/**/__init__.py` before `tests/**/_*.py` in target ordering so package boundaries
  remain declaration-only.
- Limit top-level spacing normalization to rebuild/scaffold paths. Existing divider normalization
  should not take ownership of generic formatter whitespace.
- Preserve import group blank lines during scaffold extraction for `Imports` content so rebuild
  output remains a fixed point after ruff.

---

## Risks / Trade-offs

- More files resolve as shared proof support. Mitigation: normalize existing underscore support
  modules and add context-resolution regression tests.
- Full scans are more expensive when module-layout policy changes. Mitigation: trigger full scans
  only for module-layout schema/tooling surfaces.
- Rebuild output changes section placement in helper modules. Mitigation: keep the change mechanical
  and validate with module-layout, ruff, blank-line, pytest, and import-smoke proof.

---

## Migration Plan

- Add the `test_support` context and target coverage.
- Normalize existing non-`__init__` underscore test support modules.
- Add regression tests for context resolution, public/private section enforcement, rebuild
  stability, and changed-scope full-scan promotion.
- Run full module-layout and adjacent proof gates.
- Archive the OpenSpec change after live specs and validation are synchronized.

---

## Open Questions

- None.
