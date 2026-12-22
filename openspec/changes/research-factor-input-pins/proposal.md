# Proposal: Factor Input Pins

## Why

DR-0059 and DR-0060 record each factor batch with its input pin vectors, source digest and
factor version (change sequence step 7, the `research-factors` delta). Today each factor row
records the export manifest revision and fingerprint only, not the catalog snapshot the run read.

## What Changes

- **Factor input pins.** Each factor row records the input pin vector the run read — the
  catalog alias and the catalog snapshot — the day's source digest and the factor version.
- **Recompute on digest or version only.** A day is recomputed when its recorded source digest
  or the factor version differs from the manifest's latest fingerprint for the day and the job's
  version; an advanced catalog snapshot alone recomputes nothing.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `research-factors`: replaces the source record and the recompute rule with the input pin, the
  source digest and the factor version.

## Impact

The factor dataset declaration replaces `source_revision` and `source_fingerprint` with
`source_catalog`, `source_snapshot` and `source_digest`. A table of the earlier shape is derived
data the job does not read or write; drop it, or write the dataset under a new name, before the
job runs.
