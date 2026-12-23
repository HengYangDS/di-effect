# Design: Retire Exported Warehouse Partitions Only After Reconciliation

## Context

`export_lake` pulls closed trading days from a warehouse into the curated lake table and records
each committed day's `PartitionStamp` (rows, high-water mark, fingerprint) in the export manifest.
`exported_day_stamp` re-stamps one day's lake rows. DR-0060 makes the lake the authority for
history older than the service window only after that export and a checksum reconciliation, and
lets a warehouse partition past the window be deleted only then. The kit has the export and the
stamps; it has no step that decides which warehouse partitions may be dropped.

## Goals / Non-Goals

### Goals

- Decide, from the held warehouse partitions and the export manifest, which partitions past the
  service window may be deleted.
- Hold every other partition with the reason it is held.

### Non-Goals

- Issuing the delete in the warehouse, the warehouse session, or a schedule.
- DolphinDB's own cold-volume tiering (`hoursToColdVolume`, `retentionHours`).
- Expiry of lake snapshots and the warm back.

## Decisions

- **The manifest's latest revision is the authority for a day.** Revisions append per day; the
  highest revision number is the latest. A day with no revision is not exported.
- **A held partition carries its warehouse stamp.** The caller reads each held partition's stamp
  as the warehouse reports it; the decision compares it with the latest revision's stamp, so a
  partition that gained rows after its export is held as `source_changed`.
- **The lake rows are stamped again.** Each candidate day's lake rows are stamped with
  `exported_day_stamp`; a day whose lake rows no longer stamp as the latest revision is held as
  `lake_mismatch` even when the warehouse stamp matches.
- **The window boundary is one day.** `through` is the last day past the service window; a
  partition on or before it is eligible, a day after it is held as `in_window` before the
  manifest is read. The manifest is loaded only once a held partition is past the window, so a
  catalog without the export manifest still reports every in-window partition as `in_window`.
- **The decision writes nothing.** It returns the deletable days in day order and the held days
  with one of `in_window`, `not_exported`, `source_changed` or `lake_mismatch`.

### Alternatives

- **Comparing only the manifest fingerprint.** The stamp also carries the row count and the
  high-water mark; a warehouse partition that gained a row at the end matches neither.
- **Returning a plain set of deletable days.** A caller that must report why a partition stayed
  needs the reason; the held pairs carry it without a second function.

## Risks / Trade-offs

- **The warehouse stamp is the caller's reading.** The function trusts the stamp the caller
  passes for each warehouse partition; reading it from the warehouse belongs to the caller.
- **A missing manifest table raises for a past-window partition.** As with the export, a catalog
  without the export manifest raises `LakeError` rather than treating every partition as
  unexported; a held partition inside the window is decided before the manifest is read.
