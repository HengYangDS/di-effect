# SSOT Documentation Structure

- **Status**: Active
- **Last Updated**: 2026-06-09
- **Reference map**: [Docs Index](../../README.md)

The docs tree is a governed SSOT surface. Use this page to decide where a documentation fact belongs
before creating, splitting, moving, or editing a page.

## Placement Test

Classify the fact before choosing a file:

- Judgment, compression, and boundary belong to [Tao](../../../system/tao.md).
- Live behavior and acceptance semantics belong to OpenSpec specs or active changes.
- Durable architecture belongs to ADRs; durable tooling and process choices belong to DECs.
- Accepted how-to guidance belongs under `docs/guides/` or this onboarding surface.
- CI, release, registry, and operating notices belong under `docs/operations/`.
- Exploratory material stays under `docs/studies/` until promoted.
- Machine-enforced policy belongs in `docs/_meta/` or `.config/tooling/repo/`.
- Generated projection output belongs under `docs/_generated/`; the source truth remains in the
  owner records, registries, specs, or generators that produced it.
- API reference stubs belong under `docs/api/`; package code, package README files, OpenSpec specs,
  and accepted decisions remain behavior authority.

If the owner is unclear, resolve ownership first. Do not add a convenience page that restates a fact
from another authority.

---

## Knowledge Sedimentation

Rough documentation should become more precise without creating duplicate authority.

| Stage    | Legal home                                      | Exit condition                                                       |
| -------- | ----------------------------------------------- | -------------------------------------------------------------------- |
| Observe  | study, dossier, OpenSpec proposal, local note   | evidence repeats or requires a decision                              |
| Shape    | OpenSpec design/tasks, blueprint, planning note | subject owner and acceptance path are known                          |
| Canonize | live spec, ADR, DEC, guide, operation, registry | current wording can guide action                                     |
| Project  | portal, collection, generated catalog, API view | view is derivable from owner truth                                   |
| Retire   | archive, superseded decision, historical plan   | replacement owner is named or the claim is explicitly no longer used |

Promotion is extraction, not copy-forwarding. Keep the final wording in the owner surface and leave
older material as evidence with a replacement pointer.

---

## Documentation Planes

- Storage plane: real files under `docs/`, `rules/`, `skills/`, `openspec/`, packages, tools, and
  adjacent README surfaces.
- Control plane: registries, taxonomy, contracts, ownership, stable paths, generated catalogs, and
  validation profiles.
- Experience plane: Sphinx, portal navigation, collection views, and audience entrypoints.

Logical unification does not require physical centralization. The right file is the owner closest to
the subject, with generated views rebuilt from control-plane inputs.

---

## Docs Tree

```text
docs/
  README.md      kernel-first documentation entry
  index.rst      Sphinx entrypoint
  _meta/         DocOS control inputs and generated agent catalog
  _generated/    tracked generated projections only
  api/           Sphinx API reference stubs over package docstrings
  architecture/  long-lived design and package architecture
  decisions/     ADR and DEC decision families
  guides/        accepted how-to and reference guidance
    onboarding/  first-session, reading, contribution, and docs-governance entry
  operations/    CI, release, registry, blueprint, and operational notices
  planning/      plan state before it becomes current behavior
  portal/        audience, collection, and zone navigation
  studies/       exploratory, non-normative research
```

---

## Owner Roles

- [README.md](../../README.md): kernel-first entry and primary reading order.
- [index.rst](../../index.rst): Sphinx navigation.
- [\_meta/](../../_meta/registry.toml): registration, classification, ownership, contracts,
  collections, redirects, and generated catalog inputs.
- [\_generated/](../../_generated/all_docs.rst): generated views; never hand-edit as source truth.
- [api/](../../api/index.rst): authored Sphinx reference stubs; package docstrings and owner
  behavior surfaces remain source truth.
- [architecture/](../../architecture/README.md): long-lived design and package architecture.
- [decisions/adr/](../../decisions/adr/README.md): accepted architecture decisions.
- [decisions/dec/](../../decisions/dec/README.md): tooling and process decisions under accepted
  architecture.
- [guides/](../README.md): accepted methods, how-to procedures, and reference guides.
- [operations/](../../operations/notice.md): CI, release, registry, blueprint, and operational
  notices.
- [planning/](../../planning/README.md): planning state that has not become current behavior.
- [portal/](../../portal/README.md): audience navigation, collection presentation, and zone map.
- [studies/](../../studies/README.md): exploratory material before promotion.

---

## Onboarding Documents

- [Getting Started](getting-started.md): first checkout, host environment, task worktree, first
  proof, and finish path.
- [How to Read SSOT Documentation](how-to-read.md): kernel-first reading protocol by time, role, and
  subject closure.
- [SSOT Documentation Structure](doc-structure.md): docs tree, surface roles, and metadata placement
  mechanics.
- [Rules Overview](rules-overview.md): Sphinx-friendly rule-system entry without duplicating rule
  authority.
- [Guidelines Overview](guidelines-overview.md): Sphinx-friendly engineering guideline map.
- [Contributing](../../../CONTRIBUTING.md): branch roles, implementation loop, docs edits, checks,
  commits, and review.

---

## Control Surfaces

Primary DocOS control owners:

- [registry.toml](../../_meta/registry.toml): canonical document list and document IDs.
- [contracts.toml](../../_meta/contracts.toml): quality contracts by path pattern.
- [taxonomy.toml](../../_meta/taxonomy.toml): document domains and default classification.
- [collections.toml](../../_meta/collections.toml): audience and topic groupings.
- [ownership.toml](../../_meta/ownership.toml): owner and review cadence.
- [redirects.toml](../../_meta/redirects.toml): stable redirects for moved documents.
- [catalog.json](../../_meta/catalog.json): generated machine catalog.
- [agent_manifest.json](../../_meta/agent_manifest.json): generated agent-facing index.

Editing an existing registered document usually changes only the owner document plus focused proof.
Adding, removing, or moving a document changes the control surfaces too; regenerate or check
generated artifacts through the `di-effect docs ...` command plane.

---

## Format Rules

- Use ATX headings and do not jump heading levels.
- Keep tables narrow; use lists when prose would create wide cells.
- Let the repository normalizer place thematic breaks; do not use `---` as metadata punctuation.
- Use `README.md` for true directory indexes.
- Use lowercase `kebab-case.md` for ordinary Markdown documents.
- Keep the required metadata block immediately after H1 with top-level single-line bullets.
- Keep Markdown native; do not add MyST or Sphinx directives to `.md` source files.

---

## Validation

Use focused checks for onboarding edits:

```bash
di-effect docs normalize markdown thematic-breaks --check docs/guides/onboarding
di-effect docs check governance naming docs/guides/onboarding
di-effect docs check governance registry-validation docs/guides/onboarding
di-effect docs check quality ssot-metadata docs/guides/onboarding
di-effect docs check content doc-anchors docs/guides/onboarding
di-effect docs check fast docs/guides/onboarding
```

Use `di-effect docs artifacts control --check` when registry or generated DocOS artifacts are in
scope.
