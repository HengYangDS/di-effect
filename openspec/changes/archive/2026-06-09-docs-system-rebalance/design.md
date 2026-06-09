# Design: Docs System Rebalance

---

## Context

Current facts on `dev`:

- DocOS registry contains 249 documents.
- `di-effect docs rebalance --config .config/tooling/docs/rebalance.toml` reports 46 findings.
- The findings mix 28 split candidates, 2 merge candidates, 3 flat-directory violations, 11 fanout
  violations, and 2 directory-depth violations.
- Some findings are actionable content debt; others are false positives for generated projections,
  decision-series storage, canonical top-level sections, or intentionally dense reference surfaces.

The design must therefore close findings by disposition, not by adding arbitrary files.

---

## Goals / Non-Goals

**Goals:**

- Reduce actionable docs debt while preserving SSOT, MECE, DRY, redirectability, and
  source/generator ownership.
- Keep current authority in the narrowest owner surface.
- Make generated projections smaller or explicitly derived through generator ownership.
- Convert non-actionable rebalance findings into tracked policy with concrete reasons.
- Preserve reader navigation: landing pages should route by audience and task; deep pages should
  remain reachable but not dominate entrypoints.

**Non-Goals:**

- No mechanical splitting of every large file.
- No new top-level docs ontology or parallel lifecycle.
- No hand-authored source truth under `docs/_generated/`.
- No runtime package behavior changes beyond docs tooling needed to classify documentation structure
  correctly.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/proposal.md`, `design.md`, `tasks.md`, and delta specs.
  - `di-effect repo openspec official validate`.
  - `di-effect repo openspec official archive`.

- Repo-local extensions retained:

  - DocOS registry, catalog, fact ledger, toctree, ontology, and quality inventory generators.
  - `di-effect docs rebalance` as the advisory structure-health analyzer.
  - `docs/_meta/redirects.toml` as compatibility metadata.

- Rejected parallel workflow:

  - A new docs cleanup ledger outside DocOS registry and documentation-debt-ledger is rejected
    because it would duplicate lifecycle authority.

---

## Decisions

- Treat rebalance findings as triage signals, not automatic edit commands. A finding closes only
  through one of four dispositions: owner split, archive compression, generator projection repair,
  or justified non-actionable policy classification.
- Preserve decision-series shape unless the decision owner supplies a semantic collection split.
  ADR/DEC flat-list warnings are not automatically actionable because the filename and ID sequence
  are the primary retrieval contract.
- Keep generated projection authority in generator code and source registries. Generated Markdown
  may be regenerated, but source changes must live in the generator or owning metadata.
- Keep docs physical layout authority in `.config/tooling/repo/artifacts.toml`: top-level docs
  entries, `_meta` control/projection files, archive roots, and docs runtime artifact root entries
  are policy facts, not checker-local constants.
- Split guide families only when the split creates a better reader path: overview, concepts,
  recipes, reference, operations, or archive/evidence. Do not split a cohesive reference table into
  tiny pages.
- For historical planning fragments, prefer one ledger per packet family over many micro-pages when
  the standalone pages are below the useful retrieval threshold.

---

## Risks / Trade-offs

- Risk: Over-classifying findings as non-actionable can hide real navigation debt. Mitigation: every
  policy exception must name the owner role and reason, and future rebalance runs still emit
  unclassified findings.
- Risk: Splitting active docs can break links. Mitigation: preserve anchors when possible and add
  redirects for moved files.
- Risk: Generator changes can stale tracked projections. Mitigation: run artifact, registry,
  toctree, ontology, and quality inventory checks after every phase.

---

## Migration Plan

- Phase 1: Compress remaining archive micro-fragments and update redirects.
- Phase 2: Repair generated projection size through generator policy or split outputs.
- Phase 3: Add rebalance disposition policy for non-actionable storage-shape findings.
- Phase 4: Normalize decision docs only where semantic extraction improves authority or retrieval.
- Phase 5: Re-architecture data-platform guides by reader task and document role.
- Phase 6: Compress reference guides through landing/reference separation and generated ownership.
- Phase 7: Triage operations blueprints into current authority, archive evidence, or retained plan.
- Phase 8: Update navigation/portal surfaces for progressive disclosure.
- Phase 9: Lock governance by updating debt ledger, generated projections, OpenSpec archive, and
  closeout evidence.

---

## Open Questions

None.
