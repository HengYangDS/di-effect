# Design: Current Study Status In The Research Pages

## Context

`docs/research/README.md` defines a study's Status: Candidate (nothing has promoted it),
Promoted (a decision record or an OpenSpec Change proposal took up its recommendation and cites the
study), Promoted in part (names what still waits), Superseded, Retired. Each study repeats that
Status on its page and the index carries a row. Separately, ETHOS's docs-registry defines front
matter `state` as lifecycle only: `canonical` is the page that is the current carrier of its
subject, `archived` keeps history; the departing values `active`, `planned` and `experimental`
became `canonical` in Change `docs-canonical-state`.

## Goals / Non-Goals

### Goals

- Each study's Status line and index row state what the records of this repository show now.
- The index states that front matter `state` is lifecycle and independent of the Status.
- The template teaches only the admitted front matter state and the full Status vocabulary.

### Non-Goals

- Promoting a recommendation that no record or Change took up.
- Rewriting the evidence, findings or recommendations of a study.
- Touching `dolphindb-evaluation` and `platform-governance-patterns`, whose Candidate status the
  records confirm.

## Decisions

### D1. The Status follows the promotion rule its owner states

Each Status line names the record or Change that took a recommendation up, with the date, as the
README's rule asks; nothing is marked promoted without one. Where a Change took up a carrier in
part or through its design rather than its proposal, the line says so. Dated statements about
what was true on a day stay dated; a current fact that differs is added with its date and source.

### D2. Lifecycle state and study Status are separate axes

The README gains one paragraph after the Status table: `state: canonical` marks the page that is
the current carrier of its subject, and `archived` a page kept for history that states nothing
current; a study that is the directory's current carrier carries `state: canonical` whatever its
Status. The template's instruction changes from the departed `state: experimental` to
`state: canonical`, and its Status list names all five values.

## Risks / Trade-offs

- A reader of the Status line may take the list of carrier Changes as a claim that every row
  landed unchanged; each line names only what the archived Changes and their proposals record.
- Check 1 of the ruling-and-code-differences study was not repeated after
  `tooling-core-runtime-convergence` landed; the study keeps that dated statement and its Status
  line names it.
