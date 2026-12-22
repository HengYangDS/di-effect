# Design: Factor Input Pins

## Context

DR-0059 and DR-0060 require the `research-factors` delta: source pin vector and digest, factor
version, commit per batch. The daily bar factors job already verifies each manifest-listed day's
lake rows against the export manifest's latest revision, derives the day, and replaces it in
`research.bar_factors_daily` in one transaction. Its rows record `source_revision`,
`source_fingerprint` and `factor_version`, and a day is recomputed when its revision, fingerprint
or version differs.

## Goals / Non-Goals

### Goals

- Record on each factor row the input pin vector it read, the day's source digest and the factor
  version.
- Recompute a day only when its source digest or the factor version changed.

### Non-Goals

- Cross-catalog pin vectors: the job reads one catalog, so its pin vector holds that catalog's
  alias and snapshot.
- Pinned reads of the job: the pin is recorded provenance, not a read mode.
- Dropping or migrating an earlier-shape factor table: it is derived data.

## Decisions

- **The input pin is the catalog alias and the catalog snapshot the run read.** The alias is the
  only catalog name the job has without new configuration; the snapshot is the catalog's latest
  snapshot when the transaction starts. Columns `source_catalog` and `source_snapshot` hold the
  vector; `source_digest` holds the export manifest fingerprint of the day's latest revision.
- **Recompute is keyed on the source digest and the factor version, not on the snapshot.** The
  job's own commit advances the catalog snapshot; keying on the snapshot would recompute every
  day on every run. A new export of a listed day changes its digest, which recomputes it; a
  commit that leaves every listed digest as it was, including the job's own earlier commit,
  recomputes nothing. One transaction commits the whole batch.
- **`source_revision` is dropped.** The digest identifies the revision's content; the revision
  counter added no check the digest does not already make.

## Risks / Trade-offs

- **The recorded snapshot is stale for days not recomputed.** A row keeps the pin it was derived
  under; provenance for a day is its digest, which the manifest traces to the export run.
- **The factor table's columns change.** A table of the earlier shape is not read or written by
  the job; the operator drops it or writes the dataset under a new name.
