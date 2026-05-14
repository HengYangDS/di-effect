# Design: Harden Decision Ledger Specificity

---

## Context

ADR and DEC ledgers are authority history, not prose decoration. A row that cites only
`[Decision](#decision)` can be valid Markdown while still failing the evidentiary purpose of the
ledger: it leaves the reader to rediscover which part of the record supports the change.

---

## Goals / Non-Goals

**Goals:**

- Make broad-only evidence anchors invalid at both authoring time and scan time.
- Keep one shared classifier so update and validation semantics stay aligned.
- Raise historical evidence from "somewhere in the decision section" to a paired support shape.
- Preserve truthful historical scope without fabricating missing proofs.

**Non-Goals:**

- Do not require subsection-perfect reconstruction for every old row in this change.
- Do not reject broad anchors when they are paired with a concrete supporting section or artifact.
- Do not change semantic decision versions for evidence-pointer repair.

---

## Decisions

- Treat exact evidence values like `[Decision](#decision)`, `[Context](#context)`,
  `[Summary](#summary)`, and `[Evidence](#evidence)` as under-specific.
- Allow paired evidence such as `[Problem Statement](#problem-statement) + [Decision](#decision)` or
  `[Decision](#decision) + [Rationale](#rationale)` because it identifies both the ruling and its
  supporting context.
- Keep frontmatter plus ledger evidence valid for rows whose authority delta is metadata
  normalization or supersession projection.
- Make the historical metadata checker blocking once all existing broad-only rows are migrated.

---

## Risks / Trade-offs

- Pairing broad sections is not as strong as proof-path evidence. It is still materially better than
  a single broad anchor and remains honest for old rows where no separate proof artifact exists.
- A stricter rule may reject simple authoring attempts. That is intentional: new semantic revisions
  should provide a concrete section, spec, proof, registry, or review artifact.

---

## Migration Plan

- Add the under-specific classifier to shared ledger quality.
- Wire it into metadata validation and update authoring.
- Rewrite broad-only historical rows to paired evidence.
- Update guidance, templates, OpenSpec, and focused tests.
- Validate, archive, commit, and locally close out.

---

## Open Questions

- None.
