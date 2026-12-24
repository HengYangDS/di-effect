# Design: Retire Exported Warehouse Partitions In The Warehouse

## Context

`retirable_partitions` decides which held warehouse partitions past the service window may be
dropped after their export and checksum reconciliation, from the warehouse stamp the caller passes
for each day. The DolphinDB source connector lists a table's closed days and fetches one day's
rows. The decision deletes nothing and reads no warehouse; the caller had to stamp the warehouse
days and issue the delete itself, with no code for either.

## Goals / Non-Goals

### Goals

- Drop from the warehouse the partitions the retirement decision marks retirable.
- Read each held warehouse day's stamp from its rows, as the export does.
- Keep a day whose warehouse rows change after the decision read their stamp.

### Non-Goals

- DolphinDB's cold-volume tiering (`hoursToColdVolume`, `retentionHours`).
- A schedule, a pipeline step or a warehouse session.
- Expiry of lake snapshots and the warm back.

## Decisions

- **The apply step reads the warehouse stamps itself.** `retire_exported_partitions` lists every
  day the warehouse holds, stamps each day's rows with `source_day_stamp`, and passes the map to
  `retirable_partitions`. The caller no longer builds the held map by hand.
- **A warehouse day's stamp is the lake encoding of its rows.** `source_day_stamp` registers the
  day's rows through the export's own conversion and stamp, so the warehouse stamp and the
  exported stamp are computed by one path.
- **A deletable day is stamped again just before its drop.** When the second stamp differs from
  the one the decision read, the day is held as `source_changed` and kept; a delete never runs on
  a stamp the decision did not see.
- **The drop verifies the count.** `drop_day` deletes the day's rows and counts the day's rows
  again; rows remaining for the day raise `LakeError`, so a failed delete is not reported as a
  retired day. The result's `deletable` days are the days actually dropped.
- **The drop deletes the day's rows with `delete from`.** The statement is the one the warm-back's
  load already replaces a day with, and it does not depend on how the table is partitioned. The
  kit does not declare the DolphinDB table's partition scheme, so `dropPartition` is not used.

### Alternatives

- **Taking the held map from the caller and only adding a delete.** The caller would still
  duplicate the export's row registration and stamping, and could pass stamps that disagree with
  the warehouse.
- **Dropping without a second stamp.** A warehouse day that gained rows after the decision read
  its stamp would be deleted with unexported rows in it.

## Risks / Trade-offs

- **Two warehouse reads for a deletable day.** The stamp is read once for the decision and once
  before the drop; the second read is the price of not deleting rows the decision did not see.
- **A change that lands between the second stamp and the delete is not caught.** DolphinDB
  offers no compare-and-delete across the two scripts; the window is one script round trip.
- **Whether DolphinDB reclaims an emptied partition's files is unverified.** The drop empties the
  day's rows; whether the server removes the partition and frees its storage is not measured
  against a running server, and the unit suite proves the statement sent, not the server's effect.
- **Every held day is stamped, including days inside the window.** The decision discards the
  stamps of days after `through`; with a long window that is a full-day read per held day that
  the decision does not use. Passing only past-window days would need the decision to take the
  window separately from the stamps.
