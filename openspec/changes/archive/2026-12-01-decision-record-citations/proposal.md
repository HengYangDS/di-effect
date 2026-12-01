# Proposal: Cite Only Published Commits In The Decision Records

## Why

Twenty-one citations under `docs/decisions/` name commits that no published branch holds. They lie
on the work branch named for 2026-10-08, whose first commit is dated 2026-10-11; what `dev` holds of
that work came in as the one commit `6726a0f6a` on 2026-11-28. A reader of the published history
cannot open them, and the index's pointers to the last version of eight withdrawn records and of
DEC-006 lead nowhere. On 2026-12-01 the owner decided that each of these citations should name a
commit of the published history.

## What Changes

- The index of the records states that every commit a record cites is in the published history, and
  that a change made by the work of 2026-10-11 to 2026-11-28 is cited at `6726a0f6a`, with the date
  on which the work made it.
- The line of each withdrawn record (0038, 0039, 0042, 0043 and 0045 to 0048) and of DEC-006 names
  the last commit of the published history that wrote its file, with the identity the file had
  there, and the index's two rules, which named the commit where the file last existed, now name
  that commit.
- DR-0020, DR-0034, DR-0035, DR-0037 and DR-0041 cite `6726a0f6a` for the removals they record.
- The appendix of DR-0029 points at the published edition of its benchmark table, at `3bdc6e80e`
  (2026-06-09), under the appendix's earlier path.
- DR-0049 says that its measurement of 2026-11-14 ran at a commit that the published history does
  not hold.

No ruling changes, and no behaviour.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None: the Change holds no spec delta.

## Impact

Eight files under `docs/decisions/`: the index, six records and one appendix.

## Out Of Scope

- The studies under `docs/research/` cite 28 commits of the same work branch in 218 places, 20 of
  them in inline code in 166 places, mostly the commits their runs ran at. How they are treated is
  put to the owner on its own.
- The archived Changes under `openspec/changes/archive/` are history and keep their text.
- Whether the work branch is retired.
