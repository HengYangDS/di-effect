# Design: absorb-design-prep-doc-uniqueness-policy

---

## Context

`.config/tooling/repo/doc_uniqueness.toml` already declares defaults, filters, and normalization
patterns, and `di_effect_tooling.repo.docs.quality.uniqueness` already validates that policy. The
runtime under `di_effect_tooling.docs.quality.corpus.uniqueness` only performed exact comparisons
over raw whitespace-normalized text, leaving the policy unused.

---

## Goals / Non-Goals

**Goals:**

- Make the tracked DocOS uniqueness policy executable.
- Absorb the retained DolphinDB DDL template skip substring with runtime proof.
- Preserve a simple py36-compatible implementation.

**Non-Goals:**

- Introducing heavyweight semantic similarity dependencies.
- Changing warn-only reporting semantics.
- Broadly changing DocOS quality command routing.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folder under `openspec/changes/`.
  - Capability delta for `document-lifecycle`.
  - Official archive workflow for closeout.

- Repo-local extensions retained:

  - `.config/tooling/repo/doc_uniqueness.toml` as the uniqueness policy source.
  - `.config/tooling/repo/design_prep_resolutions.toml` as the design-prep accounting ledger.

---

## Decisions

- Use `difflib.SequenceMatcher` rather than a new dependency so current py36+ LTS support remains
  intact.
- Keep exact duplicate findings distinct from near-duplicate findings.
- Apply `min_length_ratio` before similarity comparison to avoid noisy short-vs-long matches.
- Use existing policy regexes for code fence, Markdown link, and whitespace normalization.

---

## Risks / Trade-offs

- Risk: near-duplicate checking is O(n^2) over selected docs. Mitigation: current DocOS quality
  checks are bounded by selected Markdown paths and stop at `max_pairs`; no new dependency or index
  is introduced.
- Risk: filters may hide a real duplicate in an intentionally templated family. Mitigation: the skip
  substring is narrow and documented as governed by template review.

---

## Migration Plan

- Update runtime to consume tracked policy.
- Update tracked policy with the retained skip substring.
- Add focused runtime tests.
- Validate OpenSpec, unit tests, and design-prep reports.

---

## Open Questions

- None.
