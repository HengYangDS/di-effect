# Proposal

## Why

The architecture decision of 2026-12-08 puts the research zone on DuckLake, and the pilot of
2026-12-07 proved the engine behaviours it depends on against a live catalog: an update can be read
back at an earlier snapshot, a concurrent update of the same rows is refused rather than silently
lost, and the data files are ordinary Parquet. None of that is reachable from this repository. A
research dataset built with the current kit has no snapshot identity, no way to read as of an earlier
state, and no way to say what a write did to its predecessors — so a backtest cannot pin the data it
ran on, and two jobs that overlap produce one answer that looks right and is not.

The pilot also found two behaviours that a caller must not discover by accident: a commit that holds
staged writes can fail as a whole, and a small dataset is inlined into the catalog rather than written
as files, so the presence of Parquet files says nothing about whether a dataset is empty.

## What Changes

- A new storage module `di_effect_data.io.storage.ducklake`, beside the existing Delta helper, owning
  the research zone's dataset semantics: attaching a catalog, writing a dataset, reading it at the
  current or a named snapshot, and listing snapshots.
- The module takes its catalog connection and data path from configuration; no path, host or
  credential is compiled in.
- A new accepted capability `research-lake` states the obligations: snapshot-consistent reads, refused
  write conflicts, data files readable without the catalog, schema evolution that preserves old
  snapshots, and configuration over hard-coding.
- Acceptance runs two operating-system processes against one catalog, because a single process cannot
  falsify the conflict obligation.

## Capabilities

### New Capabilities

- `research-lake`: the research zone's dataset contract — snapshot identity, reads pinned to a
  snapshot, write-conflict refusal, catalog-independent data files.

### Modified Capabilities

None. The data-platform requirements describe the pipeline, topology and warehouse; the research
zone's storage semantics are a new owner, not a change to those.

## Impact

- `packages/di-effect-data`: one new module under `io/storage/`, one export, and its tests.
- Dependencies: DuckDB and the `ducklake` extension. DuckDB joins as an optional extra; the
  extension is DuckDB's own and no package exists for it. No new mandatory dependency.
- One version fact is corrected: the shared catalog and both DuckDB floors in the adapters manifest
  move from `1.5.3` to `2.0.1`, which is what the lock already resolves.
- No public API is changed or removed; the Delta helper keeps its surface.
- The deployment side — a Postgres catalog, a runnable export job, the phase-1 archive export — is out
  of scope here and stays with the platform's own change.
