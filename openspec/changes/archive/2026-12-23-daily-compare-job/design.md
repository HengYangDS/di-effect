# Design: A Daily Job That Publishes Compared Values With Their Verdicts

## Context

`compare_sources` judges claims given in memory. `publish_verdicts` commits verdicts only while the
tables the compare read are unchanged, and `last_verdicts` gives the next compare its previous ones.
The quant example `daily_two_source` blocks, corrects and reruns one sample day in memory. The owner
chose its sample data for the first job on 2026-12-23.

## Goals / Non-Goals

**Goals:** run that day through the lake, from claims to published values, as a scheduled job.

**Non-Goals:** real vendors; coverage, pending corrections and falsifications in the job; storing
blocked compares; a named release for the scheduled job.

## Decisions

### 1. One claims table for each dataset

The checked write compares whole tables. One table for all datasets would let each landing refuse
every open publication, so each dataset has its own, named by the caller. The columns are the fields
of a claim row; its four times are `TIMESTAMP WITH TIME ZONE`.

### 2. A claim is stored once, by its id

A landing that runs again gives the same claims with a later arrival time. A stored id whose other
fields are equal is skipped and keeps its first times, because that is when the claim became known.
A stored id with other content is refused: a changed row is a new claim with a new id. Two landings
at once must not both insert. DuckLake lets two inserts into one table commit, and documents that a
`DELETE` matching no row makes one of them a conflict, so `append_claims` starts with one and
`run_ducklake_transaction` runs the loser again.

### 3. Claims are read by key

`claim_keys` lists the keys and `read_claims` returns every claim of the given ones. A correction
may carry no `valid_from`, and two vendors may stamp one day with different times, so a filter on
valid time would drop a correction or split a day without a sign. A revocation names the claim that
it cancels and may stand under another key, so it is read with that claim. An idempotency key used
again under a key that was not read stays unseen; the guide and the README say so.

### 4. The value commits with its verdict

`write` runs after the verdicts are appended and before the commit. When it fails, nothing is
stored; when the verdicts were already published, it does not run. Each published row names its
verdict and its knowledge time, and a revision appends a row, as DR-0060 requires inside the lake.

### 5. The job

A key is `instrument|trading day`, and the key alone gives the day. For each day: take one snapshot,
read the claims of its keys and their last verdicts at it, compare at the current time, and publish.
A `StaleCheckError` runs the day again, three times at most. When every verdict would repeat the
winner, rule, contract and inputs of the last one, the day is unchanged and nothing is published.

No day stops the others: an exception becomes that day's `error` outcome, and the step fails at the
end naming each day that was not admitted, so that the orchestrator shows it. When both vendors
delete a published key, the compare passes without a verdict for it. The job blocks that day and
names the key, because the published value would otherwise stay current without a sign. A close or a
volume that its column would round is an error, because the verdict's digest covers the vendor's
value.

The claims are raw material and live in `raw`; the values are admitted by the compare and live in
`curated`. Claims are written only by `append_claims` and compared values only with their verdicts,
and the living requirements on namespaces, writers and the write discipline now say so.

`tool-survey` was run on 2026-12-23 and listed nothing that covers this.

## Alternatives Rejected

- **The claim as one JSON column.** Reading a day would open every row, and DuckLake could prune
  nothing.
- **Returning the values from the job and writing them after.** It leaves the gap this Change
  closes.
- **Failing at the first blocked day.** One vendor's bad day would hold back every later one.

## Risks / Trade-offs

- The job compares every day the claims hold on each run, so that a rule change reaches the old
  ones. A table with years of days needs a filter on what changed.
- A rule change that changes a winner blocks the day, and the scheduled job has no way to give a
  release; a person runs `publish_verdicts` with one.
- A key that both vendors deleted blocks its day until they deliver it again, because a verdict
  cannot say that a key has no value.
- A claim's `known_from` is given by the caller. One dated back before a published verdict changes
  what a read at that earlier cutoff returns.

## Migration Plan

None. No claims table exists.
