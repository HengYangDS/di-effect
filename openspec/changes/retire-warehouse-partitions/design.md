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
- **The drop verifies the read-back.** `drop_day` deletes the day's rows and reads the table back;
  rows remaining for the day raise `LakeError`, so a failed delete is not reported as a retired
  day. The result's `deletable` days are the days actually dropped.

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
