# Design: Docs Studies Research Kernel

---

## Context

`docs/studies` is exploratory, but its previous shape made exploration look like authority: many
files, nested topic trees, and duplicated templates created surface area without a strong evidence
boundary. The repair is intentionally destructive because a research area should have a small,
reviewable shape for judgment, archive, and promotion.

The implementation also touched proof support: Sphinx/MyST does not reliably render page TOCs when
Markdown headings contain file links, and policy flagged a decision graph helper that read TOML text
and then split lines manually.

---

## Goals / Non-Goals

**Goals:**

- Keep `docs/studies` small enough to scan and review.
- Preserve only research material that has a clear dossier, archive, or template role.
- Keep studies separate from normative SSOT, ADR, and OpenSpec truth.
- Keep docs build and policy proof lanes clean after the restructuring.

**Non-Goals:**

- Preserve old study paths through redirect or forwarding shells.
- Convert studies into accepted architecture.
- Introduce a new document authority plane.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/proposal.md`
  - `openspec/changes/<slug>/tasks.md`
  - `openspec/changes/<slug>/specs/document-lifecycle/spec.md`

- Repo-local extensions retained:

  - DocOS registry, catalog, and toctree generation remain the documentation-domain projection.
  - Policy fast mode remains the changed-scope proof lane.

- Rejected parallel workflow:

  - A study-specific governance dialect is rejected. The studies surface stays under the existing
    document lifecycle capability and DocOS registry discipline.

---

## Decisions

- Treat `docs/studies` as a research kernel, not a knowledge warehouse: this matches the Tao
  preference for compact judged surfaces over accumulated residue.
- Delete retired study trees instead of redirecting them: the content was exploratory and
  non-normative, so compatibility shells would create false authority.
- Keep Sphinx theme dependency in root dev requirements: `furo` is a docs-build tool dependency, not
  a `di-effect-core` optional runtime extra.
- Replace heading links with text headings plus body links: the heading remains readable while the
  Sphinx/MyST TOC avoids external reference nodes.
- Point the root Sphinx studies toctree at the new kernel surfaces: retired platform/vendor index
  paths are deleted, so the published navigation must name live dossiers and lifecycle docs.
- Use `read_lines` in the decision graph helper: the function consumes registry lines, so the
  canonical line-reader is the narrowest compliant text boundary.
- Limit design-doc count updates to the `Document` table: this prevents build-time count sync from
  rewriting unrelated reading-path links that happen to point at the same architecture files.

---

## Risks / Trade-offs

- Retired path consumers may break: acceptable because studies are non-normative and old paths are
  not compatibility contracts.
- Condensed dossiers may omit historical detail: acceptable because archive notes preserve the
  lifecycle rule, and promotion requires explicit evidence.
- Moving links out of headings changes generated anchors only where headings previously embedded
  Markdown links: local anchor checks cover the published docs surface.

---

## Migration Plan

- Replace the old study trees with root, lifecycle, dossier, archive, and template surfaces.
- Regenerate DocOS registry and catalog artifacts.
- Normalize affected Markdown and decision artifacts.
- Run docs checks, policy fast mode, and Sphinx build.

---

## Open Questions

- None.
