# Design: Docs Subject Closure Layout

---

## Context

The repository already defines the governing chain as
`tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`. Physical
documentation layout is not allowed to become a second semantic authority. The existing DocOS design
also selected a subject-authority graph while preserving distributed storage.

The current docs tree is close to that target, but `docs/onboarding/` and `docs/zones/` encode
semantic views as top-level storage roots. That duplicates `docs/guides/` and `docs/portal/`.
Meanwhile the pre-change `agent_manifest.json` exposes no machine docs even though the repository
has tracked skill interfaces, policy TOML sidecars, MCP configuration, and capability profiles.

---

## Goals / Non-Goals

**Goals:**

- Make the docs tree physically smaller without changing authority boundaries.
- Preserve all moved information through redirects and registry updates.
- Keep `docs/_meta/fact_ledger.json` as the single generated DocOS fact artifact and extend it with
  subject closure rows rather than adding another ledger.
- Make agent-facing discovery structure-first by exposing machine docs and subject closure helpers.

**Non-Goals:**

- Do not introduce a new platform, graph database, or portal framework.
- Do not rename stable decision, study, planning, architecture, operation, or API roots just to
  create a prettier taxonomy.
- Do not move non-doc authority roots into `docs/`.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folder with proposal, design, tasks, and delta specs.
  - Capability-local delta specs under `openspec/changes/<slug>/specs/<capability>/spec.md`.

- Repo-local extensions retained:

  - DocOS registry, stable paths, redirects, catalog, agent manifest, and fact ledger.
  - RepoOS surface roles as routing inputs.
  - MCP stdio servers as local bridges over generated repo facts.

- Rejected parallel workflow:

  - A new `subject_ledger.json` is rejected because it would duplicate the generated fact ledger.
  - Backstage, Antora, and MkDocs are rejected as authority layers because they would add platform
    semantics parallel to the Tao subject chain.

---

## Decisions

- Keep `docs/adr/`, `docs/dec/`, `docs/studies/`, `docs/planning/`, `docs/api/`,
  `docs/architecture/`, `docs/guides/`, `docs/operations/`, and `docs/portal/` in place. These are
  established storage boundaries and moving them would add redirect churn without reducing subject
  entropy.
- Move `docs/onboarding/` into `docs/guides/onboarding/` because onboarding is a guide subtype and
  has no independent authority role.
- Retire `docs/zones/` as authored storage because zone navigation is a portal or generated view.
- Extend existing generated artifacts instead of creating new source registries.

---

## Risks / Trade-offs

- Path churn can break links. Mitigation: update registry paths and redirects in the same change.
- Machine-doc auto-discovery can over-report files. Mitigation: include sidecar-driven rows first
  and mark unresolved subject fields as `gaps` instead of guessing.
- MCP subject helpers can become a new authority if they compute their own truth. Mitigation: read
  generated `fact_ledger.json` only.

---

## Migration Plan

- Create compact docs directories and move onboarding files.
- Merge the authored zones page into the portal surface.
- Update DocOS metadata and generated outputs.
- Extend artifact builders and MCP helpers.
- Run artifact rendering, docs fast checks, Sphinx build, OpenSpec strict validation, Ruff, and
  focused tests through the repository command plane.

---

## Open Questions

- None for this slice. Missing subject mappings are recorded as generated `gaps` rather than
  resolved by inventing new authority.
