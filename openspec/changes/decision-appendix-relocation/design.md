# Design: Move the Decision Appendix Pages Out of docs/decisions

## Context

Read on 2026-12-18 at `dev` commit `a5c636907`.

- `docs/decisions/` holds 58 records, `README.md`, and 30 directories `dr-NNNN-<topic>/`, each with
  one `appendix.md`: a diagram, a sketch or a table that illustrates its record and, by its own
  words, adds nothing to the decision.
- Each appendix page declares `subject: di-effect:decision:dr-NNNN:appendix`, `role: explanation`,
  `state: canonical` and `relations.part_of: ../dr-NNNN-<topic>.md`. Its body links to its record as
  `../dr-NNNN-<topic>.md` and to code as `../../../packages/...`; a few link to another record the
  same way.
- The beta.16 documentation contract (`docs-registry.md`) says `docs/decisions/` holds the records
  and one `README.md`, "and nothing else: no directory inside it, no template, no companion page and
  no second series." Its `[documents.role_home]` table gives the role `explanation` the home
  `architecture`, and notes that a check comparing each page with its role's home is planned after
  0.2.0. No gate enforces either rule at this version.
- The 30 records link their appendix as `[appendix](dr-NNNN-<topic>/appendix.md)`. The research page
  `docs/research/ruling-and-code-differences/departed-objects.md` defines three reference links to
  appendix pages.

## Goals / Non-Goals

- Goal: `docs/decisions/` holds only the records and its `README.md`.
- Goal: every appendix page lives in its role's home and every relative link to it resolves.
- Goal: no ruling, appendix text, diagram or code changes.
- Non-goal: the guide's appendix `docs/guides/data-platform/appendix.md`, which is not in
  `docs/decisions/`.
- Non-goal: bringing the other pages whose role differs from their role home to their homes.

## Decisions

### D1. One directory under docs/architecture

The pages move to `docs/architecture/decision-appendices/dr-NNNN-<topic>-appendix.md`, with one
`README.md` (role `index`) listing them. The role `explanation` has the home `architecture`, and the
directory name states that these pages are the appendices of decision records. Flat files with the
`-appendix` suffix keep one directory with 30 children beside one index, where a directory per
record would create 30 single-child directories, and the page name stays readable outside its
directory.

The path sits three levels below the repository root, as `docs/decisions/dr-NNNN-<topic>/appendix.md`
did, so the code links `../../../packages/...` in every page stay valid without change.

Alternatives: keep the pages under `docs/decisions/` (against the directory rule); fold them into
the record bodies (the contract bars code blocks from a record body and the pages say they add
nothing to the decision); put them under `docs/guides/` or `docs/reference/` (other roles: how-to
and reference, where these pages are explanation).

### D2. Identity and metadata

Each page keeps `subject: di-effect:decision:dr-NNNN:appendix`, `role: explanation` and
`state: canonical`; the move updates only `relations.part_of` to
`../../decisions/dr-NNNN-<topic>.md`. The contract says a move updates incoming links "while
preserving subject identity".

### D3. Links

- In each record, `[appendix](dr-NNNN-<topic>/appendix.md)` becomes
  `[appendix](../architecture/decision-appendices/dr-NNNN-<topic>-appendix.md)`.
- In each appendix page, links to a record `../dr-NNNN-<topic>.md` become
  `../../decisions/dr-NNNN-<topic>.md`.
- In `docs/research/ruling-and-code-differences/departed-objects.md`, the three reference-link
  definitions to appendix pages point to the new paths.
- `docs/architecture/README.md` states the new count and routes to the appendix index.

No other page changes.

## Risks / Trade-offs

- A wrong relative path fails the `markdown-links` gate and the `part_of` relation fails the
  `docs-registry` gate.
- No gate enforces the directory rule or the role homes yet, so the proof shows the new tree and
  link health, not the rule itself.

## Migration Plan

None: no behaviour changes.
