# Design: Skill Evidence Marker Normalization

---

## Decision

Extend the existing explicit marker extraction with subject-first marker forms, then reuse the
current normalization path.

Accepted forms stay narrow:

- English: `skill gap: <name>`, `skill needed: <name>`, `skill missing: <name>`,
  `skill candidate: <name>`, and `skill opportunity: <name>`.
- Chinese: `技能缺口：<name>`, `技能需要：<name>`, `技能缺少：<name>`, `技能候选：<name>`, and `技能机会：<name>`.

The scanner still does not infer candidate names from generic prose. Extraction must produce a
machine-shaped `<name>` token, and candidate handling then follows the existing canonicalization
rules:

1. Existing tracked skill names win.
1. Existing namespaced forms such as `di-effect-<name>` win.
1. Fully namespaced repository portfolios default bare unknowns to `di-effect-*`.
1. Otherwise the extracted name remains unchanged.

---

## Rationale

This is a grammar normalization, not a new discovery model. It closes a common evidence-shape gap
without making the scanner guess from open-ended language.

---

## Validation

- Focused evidence-mining tests for English and Chinese subject-first markers.
- `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- OpenSpec validation, archive-layout, live-spec-diff, and spec-deltas.
- Changed-scope policy.
