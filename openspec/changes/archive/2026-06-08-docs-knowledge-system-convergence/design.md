# Design: Docs Knowledge System Convergence

---

## Context

The repository already treats documentation as a governed knowledge surface rather than a loose
Markdown tree. Current authority is distributed by subject: Tao owns judgment, OpenSpec owns live
change semantics, ADR/DEC records own durable decisions, guides and operations own accepted use,
studies own candidate evidence, and generated artifacts own projections.

The design problem is therefore a convergence problem. The docs tree should be easier to discover
and extend without adding a second knowledge platform or flattening all documents into one directory
taxonomy.

---

## Goals / Non-Goals

**Goals:**

- Make docs purpose explicit: convert rough knowledge into current authority, preserve evidence, and
  route readers to the owning truth.
- Keep discovery progressive: start from small role/task routes, then expand to authority chains,
  owner surfaces, generated catalogs, and historical evidence only when the current owner is still
  unclear.
- Preserve SSOT, MECE, and DRY by making generated views, portal views, archive indexes, and API
  reference stubs explicitly non-canonical unless they are the owning surface.
- Improve machine classification for generated docs without adding a new lifecycle workflow.
- Leave room for future refinement through metadata, relations, registry rows, and generated views
  before creating new directories or document classes.

**Non-Goals:**

- No directory-first rewrite of the whole documentation tree.
- No new workbench, inbox, lifecycle state machine, or knowledge database.
- No compatibility wrappers or forwarding documents.
- No migration to a different documentation renderer.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/proposal.md`, `design.md`, `tasks.md`, and capability delta specs.
  - `openspec/specs/document-lifecycle/spec.md` for governed documentation lifecycle semantics.
  - `openspec/specs/repo-ontology-governance/spec.md` for typed identity and derived projection
    semantics.

- Repo-local extensions retained:

  - DocOS registry, taxonomy, collections, contracts, stable paths, catalog, fact ledger, and agent
    manifest under `docs/_meta/`.
  - Sphinx/MyST rendering via `docs/index.rst` and authored API stubs under `docs/api/`.
  - Planning and studies as repo-specific evidence and exploration zones.

- Rejected parallel workflow:

  - A separate DocOS lifecycle workflow was rejected because OpenSpec, ADR/DEC, planning archive,
    studies, and registry relations already express the rough-to-canonical path.
  - A directory-first Diataxis rewrite was rejected because it treats path as identity and would
    break useful locality across rules, skills, packages, operations, and OpenSpec.
  - A hand-authored generated-directory README was rejected because `docs/_generated/` must remain a
    generated-output storage boundary.

---

## Decisions

- Select the subject-authority graph design. Each document is classified by Subject, Role, State,
  and Relation; views are projections over those axes rather than new owners.
- Treat `docs/planning/README.md` as the routing authority for planning sediment, while archived
  planning files remain historical evidence only.
- Treat `docs/_generated/` as tracked reproducible projection output. Its owner facts live in
  registry, taxonomy, generator inputs, and the source records it projects.
- Treat `docs/api/` as authored Sphinx API-reference control files over package docstrings. It is
  discoverability for public APIs, not behavior authority over package code or OpenSpec semantics.
- Classify generated docs with a dedicated generated-projection domain because `_generated/` is a
  real top-level storage boundary and should not be folded into repository root identity.
- Keep flexibility through relations and metadata first. Add a new directory or document class only
  when existing Subject, Role, State, and Relation fields cannot represent the distinction without
  ambiguity.

---

## Risks / Trade-offs

- Registry drift: update generated artifacts and run registry checks after changing classification.
- Over-explanation: keep top-level pages short and route deeper reasoning to the operating model.
- Archive confusion: make planning archives evidence-only and route current action to owner
  surfaces.
- Generated-surface ambiguity: keep `_generated` explanations outside the generated directory.

---

## Migration Plan

- Create OpenSpec proposal, design, tasks, and delta specs.
- Update docs entry, structure, operating model, planning, portal, API index, taxonomy, and registry
  in one task worktree.
- Regenerate DocOS control artifacts and derived documentation indexes.
- Run official OpenSpec, docs, and policy validation.
- Archive the OpenSpec change, commit the task branch, and close out through the repo task-branch
  workflow.

---

## Open Questions

- None. Future physical moves should use the same tests: one subject owner, no duplicate current
  authority, and generated/navigation views only after the owner is declared.
