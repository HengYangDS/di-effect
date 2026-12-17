# Proposal: Move the Decision Appendix Pages Out of docs/decisions

## Why

The beta.16 documentation contract (`docs-registry.md`, "Decision records", "Where and what") fixes
the directory `docs/decisions/`: "It holds the records and one `README.md`, and nothing else: no
directory inside it, no template, no companion page and no second series." The repository keeps 30
appendix directories under `docs/decisions/dr-NNNN-<topic>/`, each holding an `appendix.md` page of
diagrams, sketches and tables that illustrate its decision record. The previous Change
`decision-records-contract-completion` named these pages out of scope.

The same contract fixes the role homes of the documentation root: the role `explanation` has the
home `docs/architecture/`. Each appendix page declares `role: explanation`. Moving the pages to that
home puts the directory and the page metadata in line with the contract.

## What Changes

- The 30 appendix pages move from `docs/decisions/dr-NNNN-<topic>/appendix.md` to
  `docs/architecture/decision-appendices/dr-NNNN-<topic>-appendix.md`. Each page keeps its subject,
  role, state and content; its `part_of` relation and its links to decision records point to
  `../../decisions/...`.
- `docs/architecture/decision-appendices/README.md` (role `index`) lists the 30 pages with their
  records, and `docs/architecture/README.md` routes to it.
- Each of the 30 decision records points its appendix link at the new path, and the three
  reference-link definitions in `docs/research/ruling-and-code-differences/departed-objects.md`
  point at the moved pages.
- `docs/decisions/` then holds only the decision records and its `README.md`.

Out of scope: any change to a decision ruling, to an appendix's text or diagrams, the guide's own
appendix `docs/guides/data-platform/appendix.md`, and the historical paths the pages name in prose.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The Change moves documents and repairs their links; no requirement changes.

## Impact

- Documents: `docs/decisions/`, `docs/architecture/`, and one page under `docs/research/`.
- Behaviour: none.
