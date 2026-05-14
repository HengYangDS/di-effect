# Proposal: Harden Decision Ledger Specificity

---

## Why

The previous ledger repair removed generic tokens such as `Decision body`. It intentionally kept
some broad body anchors as an intermediate step, especially `[Decision](#decision)`. That is still
too weak as a final governance contract: it proves only that the row points somewhere in the record,
not that it identifies the context, rationale, boundary, consequence, spec, proof, or registry
artifact that makes the authority delta auditable.

Decision ledgers need a higher floor. Historical rows should not retain broad-only anchors, and the
update command should not allow new broad-only evidence.

---

## What Changes

In scope:

- Extend the shared ledger-quality classifier to reject broad-only evidence anchors such as
  `[Decision](#decision)`, `[Context](#context)`, `[Summary](#summary)`, and
  `[Evidence](#evidence)`.
- Apply the same rule to historical ADR/DEC metadata validation and new decision update authoring.
- Replace current broad-only ledger evidence with paired evidence: context/problem plus decision for
  initial rows, and decision plus rationale/boundary/consequence/references for amendment and
  supersession rows.
- Update ADR/DEC templates, README guidance, and the operating model.

Out of scope:

- Reconstructing every historical proof artifact that predates the current governance model.
- Requiring every evidence cell to use one exact section taxonomy across ADR and DEC.
- Adding a second decision changelog.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-ledger-specificity; reuse=extend; change=decision record
  ledgers MUST reject broad-only evidence anchors and must require evidence cells to identify a
  specific supporting context, rationale, boundary, consequence, spec, proof, registry, or review
  artifact; facet:lifecycle=validation; facet:surface=docs,cli; facet:consumer=agent,human;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Evidence Plan

- Unit coverage for broad-only evidence rejection in existing-record checks and update authoring.
- ADR/DEC metadata checks over all primary records.
- Markdown, anchor, OpenSpec, lint, type, and focused unit tests before local closeout.
