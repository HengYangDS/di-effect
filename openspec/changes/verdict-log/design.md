# Design: Publish Compare Verdicts to an Append-Only Log in the Lake

## Context

`compare_sources` judges claims in memory and returns verdict rows and one evidence row.
`run_checked_write` commits a write only when the tables its check read are unchanged. DR-0060
keeps DR-0059's verdict semantics and says that the lake holds the verdicts of the data whose
authority is the lake, append-only.

## Goals / Non-Goals

**Goals:** store the verdicts of a passing compare so that the next compare, and a read at an old
cutoff, find them; refuse a publication that would make the log ambiguous.

**Non-Goals:** storing claims, differences, corrections, release approvals or blocked compares;
writing the published values; the DolphinDB side.

## Decisions

### 1. The compared tables are locked, the log is compared key by key

`publish_verdicts` passes the tables the compare read to `run_checked_write`. The log is not one of
them. Every dataset appends to it, so locking the table would make each publication refuse every
other open one. The transaction reads the last published verdict of each judged key instead. The
commit takes the next snapshot or none, so nothing can be published between that read and the
commit, and another dataset's publication costs an attempt.

### 2. One order for each key

For each key the new verdict must be later than the last published one and must supersede exactly
it. The first rule keeps an old cutoff's answer from changing after it was read. The second proves
that the compare was judged against the log: one given no `previous_verdicts` ran without its flip
guard, and is refused when the log has a verdict. That refusal is a `StaleCheckError`, because the
answer is to read and judge again.

### 3. Publishing again writes nothing

A caller that lost the answer of a commit runs the same steps again. When every verdict is stored
with the same content, the publication returns zero rows. A verdict id that is stored with other
content is refused. For this a rerun must give the row that was published. The compare finds its
own verdict as the last one, so it now takes over what that verdict supersedes.

### 4. An evidence reference identifies its inputs

The reference gains the input digest, which covers both corrected views. Two partitions compared at
one cutoff then have two references, and a rerun on the same inputs has the same one. The digest is
taken for a blocked compare too, whose evidence row had no digest before.

### 5. Only a pass under current rules is published

A blocked or unknown compare has no verdicts. A replay under an earlier `rules_as_of` is for
reproducing a run: its verdicts would carry the cutoff of verdicts already published.

### 6. Two tables beside the manifests

`lake_verdicts` and `lake_compare_evidence` live in the catalog's `main` schema, as the export and
raw manifests do. Knowledge time is a `TIMESTAMP WITH TIME ZONE`; the evidence detail is JSON text.
The tables are created once by `ensure_verdict_log`, before the check, because creating a table
changes a definition and would make the check stale. They are not partitioned: a verdict names a
key and not a day. Partitioning by month of `known_from` would join here once the log is large
enough to need it.

`tool-survey` was run on 2026-12-23 and listed nothing that covers this.

## Alternatives Rejected

- **Locking the log like the claims.** Two hundred datasets that publish each minute would refuse
  each other without end.
- **Letting the caller write the rows with the checked write.** The order of each key would be a
  rule to remember instead of one the publication proves.
- **A unique key in the table.** DuckLake enforces none.

## Risks / Trade-offs

- Published values and their verdicts are two commits until a caller writes both. A hook that
  writes the values in the publication's transaction would join in `publish_verdicts`.
- A release is stored by its id only, inside the evidence detail; its approver is not.
- A correction that arrives for an old cutoff is judged at a new one; the old verdict stays.

## Migration Plan

None. No log exists.
