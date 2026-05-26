# Design: Skill Evidence Storage Evolution

---

## Decision

Expose evidence storage/query posture through the existing `skill-scan` report.

The report remains the SSOT for skill opportunity discovery. The new storage section is read-only
and advisory unless it finds a large unclassified evidence JSONL stream. In that case the scanner
emits an `evidence_existing_skill` row for `di-effect-skill-portfolio-governance`, because the next
work is to classify the stream owner, add a bounded reader, add compaction, or create a projection
inside existing governance.

---

## First-Principles Boundary

JSONL is a write-side primitive for append-only facts. It is appropriate when the dominant operation
is append, stream, tail, compact, or audit. It is not a general query engine and should not be
treated as prompt context.

Chronicle is the judged execution record. It remains JSONL because ordered append and durable local
facts matter more than random access. If repeated evidence shows stable long-window analytics,
joins, or random-access needs, add a derived projection with an owner rather than replacing the fact
stream.

Parser speed is not the primary storage decision. The repository already has canonical JSON/JSONL
helpers and optional `orjson` through the stdlib fast path. A faster parser may reduce CPU only
after profiling shows JSON parsing is the bottleneck; it does not fix unbounded reads, weak
classification, or missing projections.

---

## Audit Shape

The audit scans only bounded runtime roots:

- `var/system`
- `var/evidence`
- `var/reports`
- `var/tools`

It skips cache, test, temp, and virtualenv residue. For each JSONL stream it records:

- repo-relative path
- file size
- bounded tail-sample row count and bytes
- known storage role
- query strategy
- status: `bounded`, `small`, or `projection_candidate`
- recommended action

Known streams such as Chronicle, remote CI pipeline evidence, hook timing events, policy timing
history, and MCP events are marked `bounded` when the repo has an existing tail/stream reader
strategy. Unknown large evidence streams are marked `projection_candidate`.

---

## Rejected Alternatives

- New storage skill: rejected because storage posture is a skill portfolio evidence mechanism, not a
  separate subject.
- SQLite or DuckDB now: rejected because current evidence proves append/tail and classification
  needs, not repeated joins or random-access analytics.
- Required `orjson`: rejected because parser speed is secondary and optional `orjson` already exists
  behind canonical helpers.
- OPA/Rego: rejected because the policy question is local format/storage governance and proof
  routing, not a general policy engine.
