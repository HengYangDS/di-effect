# Design: Close Out The Draft That The Groups Left

## Context

See `proposal.md` for why. It was read again on 2026-12-03 at `dev` commit `f79320c68`, with the
facts below read in the same batch.

- The proposal's last line reads: "Next action: none in this proposal; every group and both entries
  of U18 have left it, the second as the Change `connector-client-placement` on 2026-12-01." Its
  section of groups names six Changes that left it, and each one is archived, with every task
  ticked:

  | Group | Archived Change                                      | Tasks | Landing commit |
  | ----- | ---------------------------------------------------- | ----- | -------------- |
  | A     | `2026-11-29-import-contract-repairs`                 | 7     | `7d5aa392f`    |
  | B     | `2026-11-29-resolution-and-run-boundary-repairs`     | 21    | `a7c8c87d8`    |
  | C     | `2026-11-29-error-hook-and-runtime-helper-repairs`   | 22    | `7186bb580`    |
  | D     | `2026-11-30-pipeline-metadata-ir-and-export-repairs` | 19    | `61edb12f7`    |
  | E     | `2026-11-30-version-floor-repairs`                   | 7     | `c8f38f7de`    |
  | none  | `2026-12-01-connector-client-placement`              | 9     | `c4a444484`    |

  Each landing commit is an ancestor of `dev` (`git merge-base --is-ancestor` answers yes for all
  six). The Changes that the proposal's order paragraph names around it are archived too:
  `tooling-core-runtime-convergence`, `governance-access-model-removal`,
  `dolphindb-adapter-repairs`, `data-platform-companion-services` and
  `decision-record-amendments`.

- Every unit, item and finding whose repair the proposal assigns to a group is named by its number
  in an archived Change: the units `U1` to `U24`, the items 1 to 28 and the findings `O1` to `O12`.
  Read on 2026-12-03 over the `*.md` files of `openspec/changes/archive/`, three rows carry no
  number anywhere, and none of them is work this Change holds:
  - U23 left the repairs by decision 12; item 1 keeps the HTTP source's own retry, and that item is
    named in `error-hook-and-runtime-helper-repairs`.
  - O4 is held by the archived Change `dolphindb-adapter-repairs`, whose proposal states the finding
    — a parameter mapping that is not empty reaches the client as a positional argument — without
    the study's number.
  - O8 leaves no work, as the study's page `outside-the-records.md` says of it.

  U19 is named once outside the six groups, in `decision-record-amendments`: that Change amended the
  records whose rows U19 held, and `DiContext` and `di.use` left with item 5 in group B.

- This draft is the only active Change in the tree, and it holds `.openspec.yaml` and
  `proposal.md` alone. OpenSpec answers `isComplete: false` for it: `design` and `tasks` are not
  written, and `applyRequires` is `tasks`. `ethos prove` previewed on `dev` the same day answers
  `block gapped` with five gaps, all of them this Change's:
  `openspec_status_incomplete`, `openspec_artifact_incomplete` for `design` and for `tasks`,
  `openspec_apply_blocked` and `commitment_invalid`. Both CI jobs that prove a pipeline
  (`.gitlab-ci.yml`, `ethos prove --host --execute --full --json`) run `ethos prove` without
  `--change`, so every pipeline on this head is blocked by the same five.

## Goals / Non-Goals

**Goals:**

- Give this Change the `design.md` and `tasks.md` that OpenSpec requires of it, written so that they
  state the truth: its groups have left, and it holds no remaining work.
- Let the draft be archived by ETHOS's flow, so that the tree holds no incomplete active Change and
  `dev` proves again.

**Non-Goals:**

- No product code and no record page changes. The repairs landed with their groups; the records were
  amended by `decision-record-amendments` and by `connector-client-placement`.
- No change to `proposal.md`. It is the record of the scope the owner admitted on 2026-11-28 and of
  each group's departure, and it already says that the draft holds no next action.
- No change to the study `docs/research/ruling-and-code-differences.md` or its parts. Its promotion
  map names the Change that carried each row, and the archive keeps that name.

## Decisions

### 1. Two artifacts that close the draft, not reopen it

The alternative was to write a design and a task list for work still to do. There is none: the
proposal assigns every row to a group, and all six groups are archived with every task ticked and
landed. Writing tasks for work that has already landed would state an untrue progress and would
promise a second landing of the same code. So `tasks.md` carries one group of verification
tasks — the checks that each group is an archived Change and that no row lacks a carrier, which a
reader can repeat — and the design states the facts that make the check meaningful.

The second alternative, archiving the draft as it stands, is refused by OpenSpec: `applyRequires`
is `tasks`, and `openspec validate --strict` passes only because the Change declares
`skip_specs: true`; a Change with no `tasks.md` is not complete, and `ethos lane archive-change`
refuses an incomplete Change.

### 2. The design states the coverage, so that the closure is checkable

A reader who archives this Change should be able to see that nothing was dropped. The table above
names each group's archived Change, its task count and its landing commit; the paragraph below it
accounts for the three rows that no archived Change names by number. Both are read from the tree at
`f79320c68` and can be read again: `/bin/ls openspec/changes/archive` finds each Change,
`git merge-base --is-ancestor` answers for each commit, and the study's promotion map names the
carrier of each row.

### 3. What the archive of this Change means, and what it does not

Archiving moves `openspec/changes/ruling-and-code-repairs/` to `openspec/changes/archive/` and
writes the archive commit. It closes the draft as a planning document; it changes no behaviour,
because every behaviour this proposal named landed with its group. The proposal's own text stays
readable under the archive path, and the study keeps naming it.

## Who Relies On What Changes

Nothing relies on this Change's files. `openspec/changes/ruling-and-code-repairs/` is read by
OpenSpec's status and validate commands, and by `ethos prove`, which blocks while the Change is
incomplete. The study page `docs/research/ruling-and-code-differences.md` names the Change in its
promotion map, and that name stays valid under the archive path.

## Files Shared With Other Changes

None. No other active Change exists in the tree.

## Risks / Trade-offs

- The design records facts about the tree rather than a plan, so it ages: a reader of the archive
  years later sees the state of 2026-12-03. That is the state this Change was written to close, and
  the task's done-when names the commands that re-read it.
- The study's promotion map still says that the repairs "go to the Change
  `ruling-and-code-repairs`". After the archive that sentence points at an archived Change. It is
  not wrong — the Change carried them — and the study is outside this Change's scope; a later reader
  who wants the pointer to name the groups has the proposal's group section as the source.

## Migration Plan

One lane, one commit of this Change's two new files. The trial runs the thirteen gates that run
alone on the lane's tree; then the whole proof, the landing, the archive of this Change by ETHOS,
a second proof on the archive commit, the landing of that commit, and the publication of `main` then
`dev`, as O84 stands.

## Open Questions

None.
