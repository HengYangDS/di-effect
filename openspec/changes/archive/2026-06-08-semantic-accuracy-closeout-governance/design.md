# Design: Semantic Accuracy Closeout Governance

---

## Boundary

Phase G extends `repo-ontology-governance` because the invariant is repo-wide semantic identity:
terms, labels, reference keys, and reviewed identifiers must resolve to concrete meanings without
introducing alternate authority surfaces.

Document-lifecycle remains the owner for Markdown reference-label mechanics. This change only
requires closeout proof to run that existing gate alongside repo ontology and DocOS proof.

---

## Decisions

- Reuse existing gates instead of adding a new semantic scanner.
- Keep `SSOT` as the single source of truth principle and govern only inaccurate project labels such
  as generic `SSOT-*` codes.
- Treat archived records as historical evidence unless a command explicitly includes archive paths.
- Delete or rename retired surfaces in place; do not create alias shells, forwarding wrappers, or
  compatibility exceptions.

---

## Proof

The closeout proof uses the existing command-plane surfaces named in the proposal and tasks:
semantic naming, identifier review, retired-term scanning, Markdown reference labels, OpenSpec
validation, DocOS validation, and diff hygiene.
