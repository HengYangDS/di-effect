# Design: Classify Meta-Skill Opportunities

---

## Context

Meta skills are second-order contracts. They do not primarily teach a domain workflow; they govern
how skills are selected, composed, evaluated, represented, secured, split, migrated, or retired.
Because they operate on the portfolio itself, they need a separate evidence category and stricter
review posture.

---

## Decisions

- Add `evidence_meta_skill` rather than overloading `evidence_new_skill`.
- Keep the taxonomy MECE:

  - `compose`: selection, ordering, orchestration, and conflict handling.
  - `evaluate`: forward tests, negative controls, trigger accuracy, and overfit detection.
  - `lifecycle`: split, merge, retire, migrate, and version decisions.
  - `represent`: schema, inventory, manifest, and structured metadata.
  - `safety`: trust, injection, provenance, and supply-chain boundaries.

- Treat explicit `meta skill: <name>` markers as direct candidate evidence.
- Keep ordinary domain skill evidence on the existing `evidence_new_skill` path.

---

## Alternatives Considered

- Create a new meta skill immediately. Rejected because the current need is a discovery mechanism; a
  retained meta skill still needs repeated evidence, a trigger boundary, and validation.
- Add meta-skill keywords to `evidence_new_skill`. Rejected because that would collapse first-order
  and second-order work into one category.
- Add an open-ended taxonomy. Rejected because broad meta labels become unreviewable catch-alls.

---

## Validation

- Unit tests cover explicit meta-skill markers and natural composition/evaluation signals.
- `di-effect repo opportunity skill-scan --check` verifies the current portfolio remains clean.
- Skill activation, docs, OpenSpec, and policy gates validate the changed code and guidance.
