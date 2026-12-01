# Design: Cite Only Published Commits In The Decision Records

## Context

See `proposal.md` for why and what. The facts below were read on 2026-12-01 at `dev` commit
`42daab556`.

- The work branch named for 2026-10-08 has its merge base with `dev` at `5c5771334`, the parent of
  `6726a0f6a`. The twelve commits that the records cite lie on that branch, dated 2026-11-01 to
  2026-11-26, and none is an ancestor of `dev`. `6726a0f6a` holds the tree of the branch's last
  commit except twelve files of six Changes under `openspec/changes/`, so every change that a record
  cites is in it.
- Every object whose removal DR-0020, DR-0034, DR-0035, DR-0037 and DR-0041 cite exists at
  `5c5771334` and is absent at `6726a0f6a`.
- The files of the eight withdrawn records and of DEC-006 keep their earlier identities in the
  published history: ADR-038, ADR-039, DEC-001, DEC-003, DEC-008, DEC-009, DEC-010, DEC-011 and
  DEC-006. Each still exists at `5c5771334` under `docs/decisions/adr/` or `docs/decisions/dec/`;
  the last published commit that wrote it is `3bdc6e80e` (2026-06-09), except DEC-003, last written
  at `987f9783a` (2026-07-13). The editions that the work branch wrote under the withdrawn numbers
  never reached `dev`: `6726a0f6a` removes the files under their earlier paths and adds none under
  those numbers.
- The benchmark table that DR-0029's appendix points at, with the same figures and environment, was
  last written at `3bdc6e80e` (2026-06-09), at the appendix's earlier path
  `docs/decisions/adr/accepted/adr-029-mapbackend-strategy/appendix.md`.

## Goals / Non-Goals

Goals: every commit in inline code under `docs/decisions/` is an ancestor of `dev`, and each
citation still leads a reader to the change or the text it names.

Non-goals: any change of a ruling or of behaviour; the studies under `docs/research/`; the archived
Changes; the fate of the work branch.

## Decisions

### 1. A change of the work is cited where it entered the published history

What `dev` holds of the work of 2026-10-11 to 2026-11-28 came in as the one commit `6726a0f6a`. A
record cites a change of that work at `6726a0f6a`, with the date on which the work made it, so that
the date keeps what the old identity told the reader. The index states this rule once, beside its
rule for withdrawn numbers.

Compared: keeping the work branch reachable on the forge, so that the old identities resolve. It
would publish the branch's run commits, which the publication of `dev` and `main` left out, and it
would bind the records to a branch whose retirement is a separate question. The owner chose the
published history.

### 2. A withdrawn number points at the published edition under its earlier identity

Each line of a withdrawn record names the last published commit that wrote its file and the identity
the file had there, as the earlier series' lines already do. That edition is older than the one the
work branch wrote; the published history holds no later one, and the line names the identity under
which it is held. The index's two rules named the commit where the file last existed, which is
`5c5771334` for every file; they now name the last commit that wrote it, the one each line cites.

### 3. A state the published history does not hold is said, not cited

DR-0049's measurement ran at a commit of the work branch whose tree `dev` never held. The record
says so and keeps its figures, rather than cite `6726a0f6a`, whose tree is a different one.

## Who Relies On What Changes

Readers of the records. No code reads a record; `docs-registry`, `markdown-links`, `markdown-lint`,
`prose` and `source-format` read them. ETHOS's archive readiness reads the Change names that a
record cites, not its commits.

## Risks / Trade-offs

- `6726a0f6a` holds the whole work in one commit: a reader finds the removal in its diff, and the
  date says when the work made it, but no published commit shows that removal alone.
- The withdrawn records' lines lead to editions that predate their last revision. The withdrawn
  rulings are not in force, so the loss falls on history only.

## Migration Plan

None: no behaviour changes.
