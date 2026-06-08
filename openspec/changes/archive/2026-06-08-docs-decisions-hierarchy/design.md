# Design: Docs Decisions Hierarchy

---

## Context

`docs/_generated/` contains tracked generated review views: full-docs toctree input, decision
graph/changelog/coverage projections, governance mapping, quality tooling inventory, and repo
ontology summary. Those files are derived artifacts, not source truth.

`docs/api/` contains authored Sphinx API reference stubs. They control autodoc/autosummary rendering
and are source files for the documentation build, even though the API content itself is generated
from package docstrings.

ADR and DEC records are authored decision truth. Tooling already models them as decision families
with shared lifecycle checks and generated cross-family projections. Their current top-level `docs/`
placement is therefore less expressive than the logical model.

---

## Goals / Non-Goals

**Goals:**

- Make decisions discoverable through one physical decision zone: `docs/decisions/`.
- Keep ADR and DEC as distinct decision families under that zone.
- Keep generated views and API stubs in their current semantic surfaces.
- Update specs, registries, navigation, tooling, tests, and generated outputs in one migration.

**Non-Goals:**

- Introduce a new decision-record family or a new source of truth.
- Add redirect wrapper files at old paths.
- Reorganize every generated artifact family under subdirectories.
- Rename ADR or DEC concepts.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/` for this active change.
  - `openspec/specs/document-lifecycle/spec.md` as the live capability owner.

- Repo-local extensions retained:

  - DocOS registry and decision-family registry remain the machine-readable repo-local contracts for
    docs navigation and decision family layout.
  - `di-effect docs decision` automation remains the repo-local authoring and projection surface.

- Rejected parallel workflow:

  - Keeping old paths as wrapper files is rejected because it creates a second document surface with
    no independent authority.

---

## Decisions

- Use `docs/decisions/adr/` and `docs/decisions/dec/`: this is the smallest path change that makes
  the decision zone visible while preserving the established ADR/DEC family boundary.
- Keep `docs/_generated/` flat for now: it is already typed as derived, and splitting it would be a
  second migration with broad reference churn but no need for the ADR/DEC move.
- Keep `docs/api/`: the directory contains authored API entry stubs, not generated output. Moving it
  would reduce convention alignment without improving authority boundaries.
- Update generated decision projections after source paths move so derived links point to the new
  canonical records.

---

## Risks / Trade-offs

- Broad path churn: mitigate by moving via Git, updating registry/tooling constants, regenerating
  projections, and running focused decision/docs gates.
- Historical OpenSpec archives contain old paths: leave archived records as historical evidence
  unless live gates require otherwise.
- External links to old paths may break: avoid in-repo wrappers; any redirect policy should live in
  external publication tooling, not source docs.

---

## Migration Plan

- Create `docs/decisions/` and move `docs/adr/` and `docs/dec/` underneath it.
- Update decision-family registry and code paths that resolve ADR/DEC family roots.
- Rewrite authored links, Sphinx toctrees, DocOS registry/taxonomy rows, and tests.
- Regenerate decision projections and docs navigation artifacts.
- Run focused decision/docs validation and archive this OpenSpec change.

---

## Open Questions

- None for this change.
