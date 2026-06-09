# Proposal: Docs Structure Boundary Hardening

---

## Why

The documentation tree has already been compressed toward SSOT source files and tracked reviewable
projections, but the closeout batch exposed three remaining regression risks:

- empty documentation output roots such as `docs/_build/` must fail even when they contain no files;
- `docs/planning/archive/` must not regress from series directories and sequence-prefixed filenames
  back into flat or ad hoc archive records; and
- Python proof must enter through the repository command plane, not repo-root `uv run pytest`.

These are structure and proof-entry contracts, not a new documentation framework.

---

## What Changes

In scope:

- Extend the existing docs structure-boundary check to reject nonconforming
  `docs/planning/archive/<series>/<prefix>-<nnn>-<slug>.md` filenames.
- Add focused regression tests for empty `docs/_build/`, flat planning archive root files, planning
  archive filename shape, and policy-catalog inclusion of the structure-boundary gate.
- Clarify onboarding proof guidance so root-level `uv run pytest` failures are treated as invalid
  evidence and tests rerun through `di-effect test run`.
- Refresh tracked DocOS metadata projections affected by the onboarding guide edit.

Out of scope:

- Creating a new docs subsystem, generated-output root, archive index layer, placeholder file, or
  alternate test runner.
- Retrofitting `docs/guides/reference/archive/` historical naming into the planning archive pattern.
- Publishing any local `task/*` or `integration/*` branch.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=docs-structure-boundary-hardening; reuse=extend; change=docs source
  structure checks now preserve empty-output-root, generated-projection, planning archive naming,
  and canonical test-entry boundaries; facet:lifecycle=validation,archive; facet:surface=docs;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/docs/governance/integrity/structure_boundary.py
    ```

  - `tests/unit/di_effect_tooling/docs/governance/integrity/test_structure_boundary.py`
  - `tests/unit/di_effect_tooling/repo/policy/catalog/slices/test_docs.py`
  - `docs/guides/onboarding/getting-started.md`
  - `docs/_meta/catalog.json`
  - `docs/_meta/fact_ledger.json`
  - `docs/_meta/agent_harness_surface_map.json`

- Interfaces, migrations, or operational risks:

  - Existing valid planning archive records are already compliant.
  - The new filename gate is intentionally scoped to `docs/planning/archive/` and does not rewrite
    other archive roots with different historical naming contracts.
