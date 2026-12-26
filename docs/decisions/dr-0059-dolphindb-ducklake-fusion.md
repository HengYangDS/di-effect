---
subject: di-effect:decision:dolphindb-ducklake-fusion
role: decision
state: canonical
decision_id: DR-0059
decision_status: accepted
date: 2026-12-18
relations:
  current_owner:
    - ../../openspec/specs/archive-lake/spec.md
    - ../../openspec/specs/research-lake/spec.md
    - ../../openspec/specs/research-factors/spec.md
    - ../../openspec/specs/data-platform/spec.md
  updated_by: [DR-0060, DR-0082]
---

# DR-0059: The Open-Format Lake as Historical Authority, With a Rebuildable DolphinDB Projection

## Context

The quant platform serves data across high, mid and low frequency, several markets and instrument
classes, and four data forms: reference data, price and volume, fundamentals, and alternative
data. Its users need every published value to be reproducible as of the knowledge held when it was
published, and need quality checks, primary and backup comparison, repair, fusion and source
preference to work on the same record. `openspec/specs/data-platform/spec.md` currently makes
DolphinDB the only primary system of record and keeps object and file storage to archive, replay
or interchange surfaces; `archive-lake` owns the export and its two-engine checksum;
`research-lake` and `research-factors` own the DuckLake snapshots, pinned reads and derivations.
DR-0051 holds that the kit describes data and does not enforce access; DR-0050 that a companion
service is supported only after one export pipeline runs on a real orchestrator; DR-0035 that the
orchestration adapter projects one compiled source; DR-0053 that lakehouse phase 1 is the only
accepted phase. The repository's zipper merge puts valid time and knowledge time on one axis, the
multi-source merge fabricates an ingest timestamp, and several declared keys, such as
`late_policy`, quality checks, `legal_hold` and `retention_days`, have no reader.

The repository owner asked for an upper-level design that fuses DolphinDB, DuckLake and this
repository's design, derived from the business need and free to break earlier choices, covering
unified authentication, business and data modeling, DQC, primary and backup comparison, repair
and fusion, orchestration and resource governance. An expert committee of eight roles met in three
rounds and reached a consensus; the owner accepted the committee's first decision, that historical
authority moves to the open-format lake and DolphinDB becomes a rebuildable projection. This record
states the decisions that follow. The Change that records it carries the full design, the
committee's reasoning and the items left to the owner and to measurement.

## Decision

These decisions govern the target design. Where one names behavior the repository has not built,
the owning specification changes with the Change that builds it.

**Historical authority and zones.** The open-format lake on object storage is the one historical
authority; DolphinDB is a rebuildable serving projection for the low-latency path, admitted only
through its own proof gates, and the hot path reads the lake directly where it does not qualify. (Replaced by
[DR-0060](dr-0060-dolphindb-primary-lakehouse.md).)
A second historical authority would need two-way replication and a conflict rule, and would leave
research with no engine-independent, snapshot-pinned history. (Replaced by [DR-0060](dr-0060-dolphindb-primary-lakehouse.md).) The lake holds two policy zones: a
facts zone with raw and curated namespaces, and a research-derived zone. Namespaces are not
authorization or retention boundaries; the catalog is. A security domain is the hard axis on
catalogs, a retention and reproducibility horizon is the second, and licence terms compile into
one of the two rather than forming a third axis. The first slice uses one catalog with declared
split rules and no fixed count of catalogs. The existing archive lake is frozen read-only, accepts
no new export, stays under classification, licence and read-only authorization, and retires when
its last dataset is migrated and reconciled; it is not registered into the lake catalog, because
registration transfers ownership of its files to compaction and expiry. Raw immutable objects are
the content authority, the catalog commit history and the claims tables are the publication
authority, and the run manifest is the record of the cut each run read.

**Time contract.** Three layers stay apart: valid time (`event_time`, half-open `valid_from` and
`valid_to`), row knowledge time (`ingested_at` for arrival and `known_from` for the platform's
published truth, both required on every table and immutable once written), and table snapshot time
(catalog snapshot id and commit time). Optional `source_published_at` with
`source_published_basis` records what the provider stated, and no path invents a time. `finality`
is a version attribute: finalising or correcting a value appends a new version with a new
`known_from`. The fact kind is event, state or attribute; the temporal shape is point or interval;
the time-travel mode is derived from the two, and a snapshot is a read pin, not a mode. Read modes
are final, provisional, as_of(k), pinned(snapshot) and audit, each declared by the contract with
its authorization and audit obligation. The committee's drafting default reads as-of by the
platform's `known_from`, offers a provider-based reading that excludes fallback rows and exposes
the basis, and lets rule versions form a second knowledge axis that follows k. A late event
appends an immutable claim and changes only an as-of view or a newly materialised version; a
published row is never rewritten. A zipper is an immutable claims table plus an as-of-k derived
view, and the zipper merge shares that derivation. `late_policy` has a reader and is separate
from a comparison's lag window. Row-level as-of holds only for immutable-append tables whose
previous versions survive compaction; a table written by physical UPDATE or DELETE is refused at
contract compile unless it is declared a derived table without row-level as-of. Compliance
deletion is the one exception: it leaves a deleted marker in a non-expiring registry or tombstone
table and an audit event.

**Retention and consistency.** Valid-time horizon and reproducibility horizon are separate values.
Expiry stays off until a pin registry, a keep-set job and their shared lock exist; a pinned read
past the reproducibility horizon fails closed and never falls back to a row-level read. Mutable
tables have a single writer, the platform's controlled writer, which holds catalog writer
credentials with a lease longer than the Pod termination grace period or a closed window; append
tables admit several writers by idempotency key. A guard row on the written table is a backstop
only, since table-level conflict detection cannot stop an earlier committer from publishing a
stale verdict. A retry is a new materialization attempt by the orchestrator that re-runs the check
and compares against the last published verdict. A check and its write in one transaction give
atomicity, not freshness.

**Business model, claims and verdicts.** The domain has nine first-class objects: instrument,
instrument alias (the one object with two validity axes), issuer, contract, calendar and session,
corporate action (which carries `known_from`), universe and membership, classification, and data
source with its licence. Facts take four shapes: an immutable event, a state fact whose revisions
append, a two-axis attribute, and a document or large object stored as a versioned object with a
manifest. One price table for every instrument is an error; the shapes and the time contract are
unified, not the columns. Sources are vendor rows, human corrections and derived values in one
claims table. A correction is a claim bound to a target: it names one target claim by claim or
version identifier, or every claim of a key within the run's cut, and it overrides that target
inside the target's own source, so the corrected side keeps the source identity and records the
correction; across sources, priority stays a contract rule. Its content type is append,
overwrite, delete or ignore; submitter and approver are distinct; the key is idempotent; it
carries its own `known_from`, assigned at publication. A version-bound correction expires when
the source publishes a newer version and leaves an expiry evidence row; a key-bound correction
reaches only the versions at the cut, and a newer source version supersedes an older correction
in the latest view. A correction applies to the source's view before fill and compare are
derived; a new correction makes dependent derived claims and the compare partition stale, and a
template, a submission or an approval is not acceptance: the partition holds a gate of unknown
until a re-materialised compare passes. A correction never invents a source identity; where the
source has no claim for the key, it binds to the business key or to a derived claim. A forward
fill is a derived claim with its own source type, reads the corrected source view, and yields to
a real observation. Every published value records its source kind and target source, and has a
verdict row naming the winning source, rule version, input digest and knowledge time. Arbitration
rules are versioned data; an unresolved conflict stays marked rather than silently resolved;
cross-table falsification may veto but never derive a value; a difference table keeps digests and
magnitudes only. Decision evidence is kept no shorter than the data's query horizon, append-only
and with row-level `known_from`; raw values stay in their domain.

**Quality gates.** A gate is pass, block or unknown, and unknown blocks. A backup's failure never
degrades silently to a single source. Running unknowns, such as a missing or timed-out check,
always block. Expected unknowns declared by the contract may take a bounded, versioned replacement
that marks the key with no winner, isolates it, sets the value to null and records the finding
without counting a pass; licence, security and redistribution checks may never take one. Waivers
are exceptions outside the contract with an owner, a reason and an expiry, and expiry restores the
block. Coverage is three-way (no coverage, no event, abnormal missing). A lag window is the
allowed difference between the two sides' knowledge cutoffs, not a scheduling offset; a threshold
boundary is recomputed in decimal; a flip guard compares against the last published verdict; an
oversized change set needs a named release.

**Identity and governance.** One OIDC identity serves four principal kinds: a person, a workload
run, a service account, and an agent, which carries its subject and actor and never inherits a
person's token. The policy is a declarative list in Git, compiled to each native owner's grants
(catalog roles, storage prefixes, Kubernetes service accounts, OpenMetadata roles, orchestrator
permissions, gateway rules and audit policy); no runtime general-purpose decision point is
introduced. Object storage and the catalog are closed to bypass: user pipelines hold no catalog
writer credentials, a reader role reads metadata only, and a short-lived reader path is the only
direct access. Classification is a lattice with least upper bound; licence constraints combine
per key (prohibitions by union, allowed purposes and regions by intersection, maximum retention
by minimum) and an empty result refuses the derivation. Audit events carry the minimal identity,
purpose, policy version, read mode, knowledge basis and pin vector fields, hold no raw values,
and are written to an append-only store outside the lake and outside Kubernetes. A data product,
its alias and its physical binding are separate: an alias change is a new version, and every read
and audit records the resolved binding.

**Orchestration and resources.** There is one lead orchestrator. The kit's IR is the only source;
the orchestrator owns only when, which partition and which cut, while the lake owns partition
state, check results and approvals. The run manifest, the pin registry and the keep-set records
live in an independent Postgres schema of equal recovery grade to the catalog, called the lake
and registry together; the orchestrator's partition state is a cache that can be rebuilt from the
lake. Repair is re-materialization on the asset graph after a revision or rule change, not a
human-wait state machine. Historical availability does not depend on the batch cluster: object
storage sits outside Kubernetes, a stateful component inside Kubernetes needs its own node pool,
disruption budget and restore drill, and the five-second path shares no node pool with batch work.
The resource declarations `resource.cpu` and `resource.memory_mb` are the single source and must
reach the Pod, with the engine's memory limit no higher than the Pod's. Spot nodes take only
rerunnable steps; publishing and catalog commits run on demand. Workload identity is a prebuilt
service account per security domain and queue. Every declared policy key has a reader, or it is
removed.

## Alternatives Rejected

- **Keeping DolphinDB as the primary system of record with a derived lake zone.** The earlier
  draft of this record held it. It creates two historical authorities and restricts open,
  engine-independent, snapshot-pinned time travel to a derived zone; the owner accepted migration
  instead. (Replaced by [DR-0060](dr-0060-dolphindb-primary-lakehouse.md).)
- **Storing all research tables inside DolphinDB.** Research loses an open file history,
  multi-engine reads and a commit-time conflict rule for overlapping writers.
- **Two-way replication between the warehouse and the lake.** Two writers of one fact need a
  resolution rule and create a second system of record.
- **Exporting curated data only to the frozen archive and keeping the lake for derived research
  tables.** The archive's proof boundary stays with the frozen archive, but the new facts zone
  holds the claims and verdicts, and the archive receives no new export.
- **Registering the archive into the lake catalog for zero-copy reads.** Registration hands
  compaction, expiry and orphan cleanup the archive's files, records absolute paths and does not
  encrypt them; it stays a Candidate behind its own gate and is refused by default.
- **Query federation across a pinned snapshot and live warehouse rows.** The join is not
  reproducible.
- **A second table format beside the lake format.** A second format is allowed only when several
  engines read and write the same tables.
- **One zipper axis for valid time and knowledge time, updated in place.** It cannot answer what
  was known at an earlier cut and inverts intervals under late events; the claims table plus a
  derived view replaces it.
- **Physical UPDATE and DELETE tables for row-level as-of.** Compaction and expiry delete the
  versions that answer the old cut; the contract refuses them.
- **A single transaction of check and write as the consistency guarantee.** It gives atomicity but
  not freshness; a single writer enforces freshness.
- **Human corrections winning on equal timestamps across sources.** A correction bound to a
  target overrides that target inside its source; across sources, priority is declared by the
  contract; a correction carries its own knowledge time.
- **Silent fallback to a single source when a backup is missing.** A failure becomes an
  abnormal-missing block or a declared, bounded replacement.
- **A quality pass-rate target as a blocking gate.** Gates are three-state; a pass rate hides
  which key failed.
- **Two lead orchestrators, or a second dependency graph in an orchestration shell.** One lead
  orchestrator; another engine may exist only as a projection adapter.
- **One table serving as both an append table and a partition-replace table.** Each table has one
  shape.
- **Kubernetes hosting the historical authority.** Object storage and the catalog's database stay
  outside the batch cluster.
- **A runtime general-purpose policy decision point in the first phases.** Policy is declarative
  and compiled to native grants.
- **Copying the internal governance practice of three mirrored tables with a manual bypass, one
  production timeline, a mutable update time and equal-timestamp fix priority.** Each contradicts
  the time contract or the single-writer rule above.

## Consequences and Boundary

The design is a target. The `data-platform` specification still makes DolphinDB the primary
system of record and SeaTunnel the primary ingest, and its tests pin the same claims; those MUSTs
and `target_architecture` change with the Change that builds them, not by this record. The zipper
fix, the removal of the fabricated ingest timestamp, the readers for `late_policy`, quality
checks, `legal_hold` and `retention_days`, and the specification deltas for `data-platform`,
`archive-lake`, `research-lake` and `research-factors` are not built here. DR-0053's phase table
stands, and this record alters no phase's acceptance condition.

What is Candidate until a proof gate passes: the lake format (DuckLake with a Postgres catalog, or
Iceberg with a REST catalog), the lead orchestrator (Dagster or Airflow, on one fair proof),
Kubernetes as deployment substrate and execution shell, DolphinDB as the hot-path projection, the
stream runtime and CDC by stream, archive registration, cold and hot tiering, automatic timestamp
as-of semantics, and the OpenMetadata projection and agent read path. (Replaced by [DR-0060](dr-0060-dolphindb-primary-lakehouse.md).) The gates and the unverified
items are listed in the recording Change. Those that bound the accepted decisions are snapshot
scale and expiry cost, the pin and expiry race and the restore drill, the catalog authorization
boundary, table-level conflict behaviour, and the archive registration gate. If the authorization
boundary fails its test, the format route is reconsidered before a default is set.

Left to the owner: the initial valid-time and reproducibility horizons, the compliance-deletion
period and the default as-of basis; whether row, column and purpose-level authorization, per-table
short-lived credentials, tamper-evident audit and multi-engine writes are first-slice
requirements; the Kubernetes boundary and data volume; production Airflow use, on-call, human-wait
approval interfaces and the proof scope; the identity provider, multi-team isolation and sensitive
data; and the proof budget, the DolphinDB licence and the agent query scope. Until each is
answered, the committee's recommendation stands as the drafting default where one is named, and
the dependent route stays Candidate.

## Evidence and Revisit

The repository owner accepted the migration of historical authority to the open-format lake on
2026-12-18, on the consensus of an expert committee of eight roles (business and data model;
temporal point-in-time; lake format and storage; authentication and governance; orchestration;
data quality, comparison, repair and fusion; resources and delivery; devil's advocate and
integrator) that met in three rounds and confirmed the merged wording. The other owner questions
remain open.

The repository facts were read at head `5a5dcbd84`: the `data-platform`, `archive-lake`,
`research-lake` and `research-factors` specifications; DR-0035, DR-0050, DR-0051 and DR-0053;
`registry.toml`; `ducklake.py`, `zipper.py`, `normalize.py`, `multi_source.py` and
`test_multi_source.py`; `audit.py`, `context.py`, `target_architecture.py`,
`optional/_catalog/packages.py`, `uv.lock` and the data-platform guides. The committee's
proof-of-concept runs covered claim derivation, late events and table-level conflict behaviour;
the items not yet measured are listed in the recording Change.

Revisit when the owner answers any open question; when a proof gate reports, in particular the
expiry and restore drill, the snapshot-scale measurement, the catalog authorization test, the
orchestrator proof or the archive registration gate; when a release of the lake format changes
access control, protected snapshots or its API; when a dataset needs a second security domain or
a second retention horizon; when the Change building the `data-platform`, `archive-lake`,
`research-lake` or `research-factors` deltas lands; or when the DolphinDB evaluation changes
status.

On 2026-12-26 the owner answered the pending confirmation items: the initial valid-time
horizon is permanent, the compliance-deletion period is deferred, the default as-of basis is
the platform's known_from, and the Kubernetes boundary, orchestration, identity, proof
budget and agent query scope are recorded in DR-0082. (Added to by [DR-0082](dr-0082-dolphindb-owner-answers.md).)
