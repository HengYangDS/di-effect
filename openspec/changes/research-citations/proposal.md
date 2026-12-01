# Proposal: Say Which Research Citations Are Outside The Published History

## Why

The studies under `docs/research/` cite 27 commits of the work branch named for 2026-10-08 in 216
places, across 14 pages, most of them the commit that a run ran at. No published branch holds those
commits: what `dev` holds of that work came in as the one commit `6726a0f6a` on 2026-11-28. A reader
of the published history cannot open them and is not told why. The index of the studies also names
an unpublished commit as the last version of its two retired studies. On 2026-12-01 the owner
decided that the index state this once, that the studies keep their text, and that the two retired
studies' lines name a published commit.

## What Changes

- Beside its rule that a study names the commit its run ran at, the index of the studies states that
  many runs of 2026-10-11 to 2026-11-28 ran at commits of the work branch, which the published
  history does not hold, and that this work reached `dev` as `6726a0f6a`.
- The lines of the two retired studies name, as the last published version, the last published
  commit that wrote each file: `734b96492` for the agent harness surface map and `2e683159b` for the
  DocOS semantic audit.

The studies' own pages do not change, and no finding or recommendation changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None: the Change holds no spec delta.

## Impact

One file: `docs/research/README.md`.

## Out Of Scope

- The studies' pages, which keep the commits their runs ran at.
- The archived Changes under `openspec/changes/archive/`, which are history and keep their text.
- Whether the work branch is retired.
