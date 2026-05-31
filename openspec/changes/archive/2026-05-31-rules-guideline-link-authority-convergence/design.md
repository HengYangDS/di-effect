# Design: Rules Guideline Link Authority Convergence

---

## Context

The native Markdown policy already owns generic link-label rejection, semantic reference-key scope,
and archive exclusions. `control-plane check guide` already imports that runtime for rules and host
projection checks, but it does not express canonical labels for common authority targets and does
not load every tracked agent activation surface that should be governed by the guide contract.

---

## Goals / Non-Goals

**Goals:**

- Keep semantic link-label policy in `.config/tooling/repo/doc_native_markdown.toml`.
- Make configured authority targets fail when live governed surfaces use raw path labels.
- Include `skills/README.md` in guide-time semantic label validation because it is part of agent
  activation.
- Keep generated docs auto-blocks as projections from existing policy owners.

**Non-Goals:**

- Broad repository prose rewrite.
- A new checker family for rules-only Markdown parsing.
- Any new skill, host wrapper root, or OpenSpec lifecycle variant.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official validate`
  - `di-effect repo openspec official archive`

- Repo-local extensions retained:

  - Native Markdown policy and reference-label runtime.
  - Agent guide contract checker.
  - Docs auto-block projections generated from `agent_guide_contract.toml`.

- Rejected parallel workflow:

  - A rules-only link parser is rejected because the document lifecycle spec already requires the
    guide check to reuse the semantic reference-label runtime.

---

## Decisions

- Extend `ReferenceLabelPolicy` with scoped canonical target label rows rather than hard-coding
  authority paths in the guide checker.
- Resolve Markdown link targets relative to the source document before comparing against canonical
  target rows so inline links and reference-style links share one path-normalization path.
- Keep canonical labels narrowly scoped to active agent/rules/projection surfaces in this batch to
  avoid converting historical archive text into current policy churn.

---

## Risks / Trade-offs

- Stricter labels can create noisy failures if the scope is too broad: limit canonical label scope
  to active entrypoint, rules, tracked skill README, and `.aiassistant/rules` surfaces.
- Auto-block labels can drift from policy: update the existing guide contract label rows so
  generated projections match the canonical visible labels.

---

## Migration Plan

- Add policy fields and focused tests.
- Normalize live affected Markdown labels.
- Regenerate docs auto-blocks where label rows are machine-owned.
- Run guide, docs, OpenSpec, skill, and changed-scope gates before archive.

---

## Open Questions

- None for this batch. Broader repository-wide canonical labels require a separate scoped batch tied
  to a specific live surface that needs stricter role naming.
