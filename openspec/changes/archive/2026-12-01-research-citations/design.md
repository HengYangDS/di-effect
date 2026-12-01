# Design: Say Which Research Citations Are Outside The Published History

## Context

See `proposal.md` for why and what. The facts below were read on 2026-12-01 at `dev` commit
`97a751b6c`.

- The studies cite 28 commits that the published history does not hold, in 218 places on 15 pages,
  counting every hexadecimal word that names a commit of this repository. All 28 lie on the work
  branch named for 2026-10-08, whose merge base with `dev` is `5c5771334`, the parent of
  `6726a0f6a`. They are dated 2026-11-03 to 2026-11-26.
- Two of the 218 places are in the index: the last versions of the two retired studies, both at the
  same commit of the work branch, of 2026-11-14, which gave both files front matter. The other 216
  are in the studies' own pages and name 27 commits, mostly the commit that a run ran at.
- None of the 27 commits has the tree of `6726a0f6a`.
- The two retired studies exist at `5c5771334`. The last published commit that wrote
  `docs/studies/dossiers/agent-harness-surface-map.md` is `734b96492` (2026-07-14), and the last
  that wrote `docs/studies/dossiers/docos-semantic-audit-20260608.md` is `2e683159b` (2026-06-09).
  The work branch then wrote the harness map twice more, on 2026-11-01 and 2026-11-03, before that
  front matter.

## Goals / Non-Goals

Goals: a reader of a study knows why a run commit of that time may not resolve and where the work
it belongs to entered `dev`; every commit that the index itself cites is in the published history.

Non-goals: any change to a study's page, finding or recommendation; the archived Changes; the fate
of the work branch.

## Decisions

### 1. One statement in the index; the studies keep the commits their runs ran at

A run commit names the state that a run tested. Replacing it with `6726a0f6a` would point at a tree
that no run tested, so the studies keep theirs, and the index says once which commits are not
published and where their work entered `dev`. The index already states that a study names the commit
its run ran at; the statement sits beside that rule.

Compared: changing the 216 places to `6726a0f6a`. It would make each citation resolve, but to a
different tree, and it would rewrite the evidence of 14 pages. The owner chose the statement.

### 2. The retired studies point at the published edition

The index's lines for retired studies serve a reader who wants the last text of a removed page. The
published history holds no later edition than the last published commit that wrote each file, so
each line names that commit. This is the rule that the index of the decision records applies to its
withdrawn records.

## Who Relies On What Changes

Readers of the studies. No code reads the index; `docs-registry`, `markdown-links`, `markdown-lint`,
`prose` and `source-format` read it.

## Risks / Trade-offs

- A reader still cannot open a run commit of the work branch; the statement says why and names
  `6726a0f6a`, whose tree differs from every tree that the runs at those commits tested.
- The editions the two retired lines name lack the front matter that the work branch added, and the
  harness map's edition lacks the work branch's two later revisions. Both studies are retired, so
  the loss falls on history only.

## Migration Plan

None: no behaviour changes.
