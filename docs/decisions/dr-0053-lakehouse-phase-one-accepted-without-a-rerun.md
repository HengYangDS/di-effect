---
subject: di-effect:decision:lakehouse-phase-one-accepted-without-a-rerun
role: decision
state: canonical
decision_id: DR-0053
decision_status: accepted
date: 2026-12-15
relations:
  current_owner: ../../openspec/specs/archive-lake/spec.md
---

# DR-0053: Lakehouse Phase 1 Is Accepted Without a Rerun

The archive lake's export and reconciliation are accepted on the week of daily runs that tested
them, although the week's final report was lost, and the week is not run again.

## Context

The lakehouse design of 2026-12-07 builds the data platform in phases, each accepted by a stated
condition. The design itself is kept outside this repository; this record carries the part of it
that the decision below depends on.

| Phase                 | Delivers                                                                         | Accepted when                                                                                                  |
| --------------------- | -------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| 0. Contract           | the design, an export pilot against a real warehouse, the manifest schema        | the pilot's checks pass against a real server                                                                  |
| 1. Archive export     | one dataset (bars) exported daily through Dagster, with scheduled reconciliation | a week of daily runs with zero unreconciled partitions, and one deliberate corruption caught                   |
| 2. Research lake      | DuckLake over Postgres; one factor dataset created, updated and time-travelled   | a concurrent update is refused, and a factor dataset is taken through the real research job from two processes |
| 3. Governance         | data contracts for the exported datasets, validation at the boundary, lineage    | a bad batch fails the run, and a lineage query answers where a number came from                                |
| 4. Hybrid replication | the archive replicated to object storage, checked manifest first                 | the replication survives a deliberate interruption mid-write                                                   |
| 5. Streaming intake   | change data capture into the warehouse                                           | an upstream schema change survives                                                                             |

Phases 1 and 2 are independent. Phase 4 may not start before phase 1 has a week of clean runs:
replicating an unreliable export only multiplies it.

Phase 1 was built by the Change `archive-lake-export`, archived at `3d0d882d8`. Its design names the
week that accepts it as work outside the Change, in an environment the owner chooses. The owner
chose a local machine. From 2026-12-09 to 2026-12-15 a DolphinDB container fed with synthetic minute
bars was exported and reconciled daily by a Dagster daemon running the source of `440de95bc`, and on
2026-12-11 one byte of the published 2026-12-03 partition was flipped in place: the file kept its
size and stayed readable, and one stored value changed.

## Decision

- **Phase 1 is accepted.** The daily reports of 2026-12-09 to 2026-12-14 show every scheduled feed,
  export and reconciliation run once, no missed or skipped schedule, and no unreconciled partition;
  every published day reads the same row count in the warehouse, the manifest and DuckDB. The
  reconciliation of 2026-12-12 caught the corruption as a checksum mismatch of 2026-12-03 and
  quarantined that partition; it is the only failed run of the week, and the partition was exported
  again on 2026-12-13 and reconciled clean. The verdict run of 2026-12-15 reported that all three
  conditions held.
- **The week is not run again.** After the verdict, its report, the run directory, the container and
  its volume were deleted; no record found says who deleted them. The daily reports were recovered
  verbatim from the records of the runs that read them. The runs of the last day and the verdict's
  report are not recoverable; only the verdict's one-line summary survives.

## Alternatives Rejected

- **Run the week again, or a shorter one.** It would replace partial evidence with complete
  evidence, at the cost of a week of a warehouse container and a daemon on the machine. The
  surviving reports already show all three conditions met through the sixth day, and the verdict
  reported the seventh. The owner chose acceptance over a second week.
- **Keep phase 1 open until the lost report is found.** Nothing that remains can recover it, so the
  phase would stay open with no way to close it.
- **Keep the acceptance only in the local evidence.** A local build tree is not a permanent archive,
  and phase 4's gate would then rest on files that a cleanup removes.

## Consequences and Boundary

- Phase 4's gate on phase 1 is met. Phase 4 still needs its object store chosen before it starts;
  the warehouse's tiered storage accepts only local paths and an S3-compatible endpoint, so the
  store must be S3-compatible.
- The acceptance covers the export and reconciliation that `archive-lake-export` built, on synthetic
  minute bars, 12,000 rows a day. It proves nothing about production volume or real rows.
- This record states the acceptance of phase 1 only. The state of every other phase belongs to its
  own Changes and specifications.

## Evidence and Revisit

The repository owner decided on 2026-12-15, on the daily reports of 2026-12-09 to 2026-12-14 and the
verdict's summary. Both are local records of the machine that ran the week and are not part of this
repository. The specification `archive-lake` owns the behaviour that was accepted.

Revisit if an export or reconciliation run fails in a way the week should have caught, or if a
Change alters the export or the reconciliation that this acceptance covered.
