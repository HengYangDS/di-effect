# Design: The Open-Format Lake as Historical Authority, With a Rebuildable DolphinDB Projection

## Context

The owner asked for an upper-level design for a quantitative data platform, derived from the
business need and free to break earlier choices, that fuses DolphinDB, DuckLake and this
repository's design and covers unified authentication, business and data modeling, DQC, primary
and backup comparison, repair and fusion, orchestration and resource governance. An expert
committee of eight roles (business and data model; temporal point-in-time; lake format and
storage; authentication and governance; orchestration; data quality, comparison, repair and
fusion; resources and delivery; devil's advocate and integrator) met in three rounds and reached
a consensus on decisions R1–R21 and their tensions. The owner accepted O1: historical authority
moves to the open-format lake and DolphinDB becomes a rebuildable projection. `DR-0059` records
the accepted decisions and their rationale; this design carries the full architecture, the
decision register, the open owner questions, the unverified items and the Change sequence. The
affected specifications are `data-platform`, `archive-lake`, `research-lake` and
`research-factors`; DR-0035, DR-0050, DR-0051 and DR-0053 bound the repository design.

## Goals / Non-Goals

**Goals.**

- One historical authority on an open table format in object storage, with DolphinDB as a
  rebuildable serving projection, and a temporal contract that answers "what did we know at k".
- One model for every frequency, market, instrument class and data form: domain objects,
  contracts, claims, verdicts, rules and evidence.
- Quality gates, primary and backup comparison, repair, fusion and source preference on the same
  record, with no silent fallback to one source.
- One identity, a declarative policy compiled to native grants, closed bypasses, and an
  independent audit.
- One lead orchestrator that owns only when, which partition and which cut; the lake owns state.
- Each ruling's reasoning, trade-off, status and the gate that would overturn it visible in one
  place.

**Non-Goals.** Building code, fixing the defects named here, writing specification deltas or
choosing a Candidate route; those are the implementing Changes in the Change sequence. Answering
the owner questions O2–O8; their recommendations and drafting defaults are recorded.

## Architecture

### 1. One semantic owner per behaviour

| Behaviour                                                  | Semantic owner                                                             |
| ---------------------------------------------------------- | -------------------------------------------------------------------------- |
| Dataset identity, lineage, pipeline description            | Kit: `dataset.id`, `PipelineSpec` and the IR                               |
| Contract fields, rules, read modes, retention              | `DatasetContract`, versioned; rule tables as data in the lake              |
| Historical facts and their arrangement                     | Lake: immutable raw objects (content authority), catalog commit and claims |
| Publication truth (`known_from`)                           | Controlled writer at commit; immutable once written                        |
| Execution cut and run manifest                             | Lake plus an independent Postgres registry schema, of catalog PITR grade   |
| Partition state                                            | Lake; the orchestrator's partition state is a derived cache                |
| Check results, verdicts, differences, waivers, corrections | Lake tables in the same catalog as claims                                  |
| Access decisions                                           | Policy list in Git, compiled to each native owner's grants and rules       |
| Access audit                                               | Independent append-only store outside the lake and outside Kubernetes      |
| When, which partition, which cut, backfill budget          | Lead orchestrator                                                          |
| Serving and hot path                                       | Read-only projection; DolphinDB only after its gates; gateway outside      |
| Frozen archive                                             | Read-only until its retirement condition is met                            |

### 2. Zones, catalogs and storage

- **Two policy zones.** The facts zone holds the `raw` and `curated` namespaces; the
  research-derived zone holds `research`. Namespaces organize data; they are not authorization or
  retention boundaries. The catalog is the only boundary: a security domain is the hard axis, a
  retention and reproducibility horizon is the second. Licence terms are not a third axis: a
  co-location prohibition compiles into a security domain, `max_retention` into a horizon.
- **Catalog split.** The first slice runs one catalog (one security domain, finite expiry
  horizon) with declared split rules. A compile-time check refuses a contract whose classification,
  co-location prohibition or retention cannot live in its catalog. Each catalog costs one Postgres
  database, one role set, one storage prefix and one PITR regime; the second horizon's high commit
  rate grows the snapshot table, so it is measured before a split (T3). A split keeps run-manifest
  semantics: a cross-catalog cut is a `(catalog, snapshot_id)` vector.
- **Storage.** Object storage is the substrate and sits outside Kubernetes. Raw immutable objects
  are the content authority. Lake files and the catalog hold publication truth. The existing
  archive lake (Hive-partitioned Parquet, read by `read_parquet`) is frozen read-only: no new
  export, still under classification, licence and read-only authorization, excluded from
  lifecycle and compaction, reconciled until its retirement condition holds. Archive registration
  through `ducklake_add_data_files` stays Candidate: it transfers file ownership to compaction,
  expiry and orphan cleanup, records absolute paths and does not encrypt; if ever taken, the
  archive gets a dedicated never-expiring, uncompressed, no-orphan-cleanup catalog and must pass
  T4'. Strict PIT over archive data is a new dataset under the new time contract, never a guess.
- **Format route (Candidate).** DuckLake 1.1 with a Postgres catalog and Iceberg v3 with a REST
  catalog are both Candidate. DuckLake is preferred if O3 names no hard requirement, the PoC
  passes, and its conditions hold: catalog equals security domain, inlining off, statistics
  limited or `skip_stats_columns` verified, a controlled writer. Any O3 hard requirement moves the
  PoC to Iceberg REST first. Iceberg REST adds a catalog service that needs high availability and
  backup; DuckLake's controlled writer is bound to the lease rule. Row and column level
  authorization and tamper-evident audit are absent in Iceberg and Polaris as well; changing the
  format does not supply them. A DuckLake 2.0 release is a review trigger.

### 3. Domain model and contracts

- **Five coordinates on every record:** definition (口径), valid time, knowledge time, source, and
  evidence.
- **Nine first-class objects.**

| Object                  | What it holds                                                                           |
| ----------------------- | --------------------------------------------------------------------------------------- |
| Instrument              | The tradable identity and its attributes                                                |
| Instrument alias        | Code mappings with two validity axes: the supplier retroactively corrects code validity |
| Issuer                  | The legal entity behind instruments                                                     |
| Contract                | Terms of the instrument (multiplier, tick, expiry, settlement)                          |
| Calendar and session    | Trading days, sessions, time zones and the code rules of each market                    |
| Corporate action        | Events that change price, quantity or identity; carries `known_from`                    |
| Universe and membership | Index membership and security pools with effective intervals (the coverage denominator) |
| Classification          | Sector and style classification with versions                                           |
| Data source and licence | Identity, owner, terms, retention, co-location bans, version; contracts pin a version   |

- **Four fact shapes, not one wide table.** An immutable event (tick, corporate action); a state
  fact whose revisions append (daily bars, fundamentals); a two-axis attribute (reference data,
  mappings); and a document or large object stored in object storage with a version-manifest
  row. One price table for every instrument is an error; the shapes and the time contract are
  unified, not the columns.
- **`DatasetContract` required fields.** Identity and version; fact shape and logical key (a
  stable source-internal code plus the business period, not the trading code); `sources[]` (id,
  kind: vendor, correction, derived; licence version; content type); time columns and read
  modes; `arbitration` (ordered candidates per field or field group, conditions, tie-break,
  evidence level, rule version); `comparison` (field comparators, decimal thresholds, precision,
  null semantics, intervals); `coverage` (rules, denominator definition and its version);
  `completeness` (expected key rules, fill rules or an explicit "no fill"); `revision` (allowed
  content types and modes with their preconditions and outcomes, approval roles, binding scopes,
  expiry rules); `window` (lag window and `late_policy`); `gate` (rule
  severity, blocking scope, flip threshold, large-batch threshold, fail-closed when a backup is
  unavailable); `quality.checks[]`; `read_modes[]` with authorization and audit obligations; and
  retention and evidence rules. The four committees' field lists merge into this one schema in
  the implementing Change.
- **Claims, verdicts and evidence.** The claims table is homogeneous: vendor rows, human
  corrections and derived values. A correction is a claim with a target: it names one target
  claim by claim or version identifier, never by a timestamp coincidence, or every claim of a key
  present at the run's cut. It overrides the target inside the target's own source, so the
  corrected side keeps the source identity and carries the correction as provenance; across
  sources, priority stays a contract rule. Its content type is append, overwrite, delete or
  ignore. Append requires the target valid time, adds a missing version, is an idempotent no-op
  when an identical version exists and is refused when a different one exists. Overwrite requires
  an existing target, may write null and is refused when the target is missing. Delete on a
  missing target is a no-op; on a matching target it masks the target in the as-of view without
  rewriting it. Ignore has no effect and does not count in the overlap check. Two effective
  corrections on one target are an unresolved conflict that blocks the gate. A correction carries
  submitter, approver (distinct from the submitter), reason, evidence reference, before and after
  digests, an idempotent key, a validity or revocation condition and its own `known_from`,
  assigned at publication; revocation is a new claim, and a submitter cannot set or backdate
  `known_from`. A version-bound correction expires when the source publishes a newer version and
  leaves an expiry evidence row; a key-bound correction reaches only the versions at the cut,
  and a newer source version supersedes an older correction in the latest view. The source's
  corrected view is what definition alignment, fill and compare read. A forward fill is a derived
  claim with its own source type and rule version that pins the corrected source view; a real
  observation arriving later wins by priority and is not a flip. A new correction makes dependent
  derived claims and the compare partition stale; a template, a submission or an approval is not
  acceptance, and a partition with a pending correction holds its gate at unknown until a
  re-materialised compare passes. A template is a suggestion bound to the verifiable target
  claim, and stays a pending item when the target is missing or already corrected. A correction
  never invents a source identity: where the source has no claim for the key, it binds to the
  business key or to a derived claim and keeps the correction source kind. Every published value
  carries its source kind and target source, and has a verdict row: the winning source, rule
  version, input digest, evidence reference, knowledge time and the verdict it supersedes.
  Arbitration rules are versioned contract fields, so a rule change replaces a published fact
  without touching data and needs approval; old verdicts stay readable at the old k. Unresolved
  conflicts stay as marked multiple rows; cross-table falsification can only veto, never derive;
  a difference table keeps digests and magnitudes only, because it combines two licences and
  possibly two security domains.

### 4. Time contract, claims and the zipper

Three layers are kept apart.

| Layer               | Columns                                                                                                                          | Rule                                                                         |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Valid time          | `event_time` (events), `valid_from` and `valid_to` half-open (state, attribute)                                                  | What the fact says about the world                                           |
| Row knowledge time  | `ingested_at` (arrival at raw; curated inherits the raw arrival), `known_from` (platform publication)                            | Both required on every table; immutable once written                         |
| Provider time       | `source_published_at` with `source_published_basis`: provider field, provider metadata, ingest fallback, unknown, not applicable | Optional; never filled with an invented value; a null value requires a basis |
| Table snapshot time | Catalog snapshot id and commit time                                                                                              | A read pin and a run-manifest field, not a contract column                   |

- **`finality` is a version attribute.** `final` and `provisional` are read predicates; final is
  not "latest". Finalising or correcting a value appends a new version with a new `known_from`.
- **Same key, same `known_from`.** The deterministic winner is ordered by `(known_from,
source_priority, revision or source_position)`; the order never depends on input arrival order.
  A correction bound to a target overrides that target inside its source, so it needs no
  tie-break at equal `known_from`; the order decides across sources.
- **Fact kind, shape and mode.** `fact_kind` is `event`, `state` or `attribute`; `temporal_shape`
  is `point` or `interval`. The mode is derived: event → append; state × point → revision;
  attribute × interval → interval; a document is a state whose payload is an object reference
  (`payload_kind = object_ref`). `snapshot` leaves the mode enum. The contract must declare the
  read modes it supports; a contract that declares `fact_kind = event` without a row-level
  `as_of` read is refused.
- **Read modes.**

| Mode                    | Predicate / pin                                 | Notes                                                                                     |
| ----------------------- | ----------------------------------------------- | ----------------------------------------------------------------------------------------- |
| `final(valid, k)`       | Latest final version with `known_from ≤ k`      | A read predicate, not "latest"                                                            |
| `provisional(valid, k)` | Provisional rows with `known_from ≤ k`          | Clearly not final                                                                         |
| `as_of(valid, k)`       | `known_from ≤ k` (optionally `ingested_at ≤ k`) | Default basis `known_from`; provider basis is a separate read that excludes fallback rows |
| `pinned(pin vector)`    | `AT (VERSION => snapshot_id)` per catalog       | Catalog-wide ids; cross-catalog pins are `(catalog, snapshot_id)` vectors; fails closed   |
| `audit(k or all)`       | All versions                                    | Requires its own authorization                                                            |

`rules_as_of` is a second knowledge axis: a rule change gives a new `known_from`, an old k reads
old rules. Each mode carries its authorization and audit obligation in the contract.

- **Claims table and as-of-k view.** The zipper is an immutable claims table: primary key,
  `valid_from`, `valid_to`, `event_time`, `ingested_at`, `known_from`, `op`, payload, hash,
  `source_priority`, `source_position`, `revision`, `finality`. The as-of view filters
  `known_from ≤ k`, splits intervals at valid-time boundaries, picks the winner per boundary by
  `(known_from, source_priority, revision)` and yields half-open intervals; a delete yields a
  closed interval or "no winner". Output has no inverted interval and the derivation is
  idempotent. A late event whose `event_time` precedes the current start appends a claim and
  changes only the view at the later k, or a new materialised version carrying the new
  `known_from`; a published row is never rewritten. The merge and apply paths share this
  derivation. Materialising a new version is a publish step: authorized, audited, and guarded by
  the flip check against the last published verdict.
- **Frequency boundaries.** Daily: a physical snapshot answers reproducibility only under the
  discipline "one transaction = one dataset, one business state"; the daily snapshot is a batch
  upper bound, not row knowledge time. Minute: snapshot-level PIT stays Candidate, bound to that
  discipline and to T3 (200 datasets committing per minute give about 288 thousand snapshots a
  day, reaching one million in about three and a half days); row-level `as_of` on append-only or
  revision tables carries minute history. Tick: append-only tables with `event_time`,
  `ingested_at` and `known_from`, partitioned by `(market, trading_day)` with a watermark for
  completeness. Factors: committed per dataset or batch with input pin vectors and factor
  version, not one snapshot per factor.
- **Frequency comparison forms.**

| Form                   | Comparison unit                        | Difference grain | Revision                                | Fill                         |
| ---------------------- | -------------------------------------- | ---------------- | --------------------------------------- | ---------------------------- |
| Tick, snapshot quotes  | Partition statistics plus sampled rows | Partition        | Correction row referencing the original | None                         |
| Minute bars            | Key × minute                           | Key              | Append                                  | Declared, marked derived     |
| Daily                  | Key × date × field                     | Key              | Append or overwrite per policy          | Zero-volume price as derived |
| Fundamentals           | Key × item × period × report version   | Key              | Rare; vendor fix first                  | None                         |
| Reference and mappings | Key × attribute × valid interval       | Interval         | New interval version; bounded rerun     | None                         |
| Corporate actions      | Event existence and elements           | Event            | Append or overwrite                     | None                         |
| Alternative data       | Batch coverage and distribution        | Batch            | Coverage registration, exclusion        | None                         |

### 5. Retention, expiry and consistency

- **Two horizons.** `valid_time_horizon` bounds how far back valid time may be asked;
  `reproducibility_horizon` bounds how long pinned reads are answered. Both are owner values (O2).
- **Expiry is required infrastructure.** Expiry stays off until a pin registry, a keep-set job
  and their shared advisory lock exist. The pin registry is an independent Postgres schema
  (`run_id`, `catalog`, `snapshot_id`, `commit_ts`, `pin_class`, `created_at`, `released_at`),
  at catalog PITR grade; a run pins catalog-level snapshots and releases them at its end; long
  reproducibility materialises inputs or records the file-list digest. The keep-set job takes the
  lock, reads unreleased pins, runs a dry-run expiry list, diffs it with the pins, rechecks under
  the lock, expires explicit versions only (never `older_than`) and writes an audit event. It
  exports `(snapshot_id, snapshot_time, changes)` of expiring snapshots to a non-expiring audit
  table; `changes` names every table and does not leave a restricted domain. A pinned read past
  the horizon fails closed.
- **Row-level `as_of` precondition.** It holds only on immutable-append tables whose row-level
  columns are all immutable and whose superseded versions survive compaction and rewrite. The
  invariant is testable: before and after compaction or rewrite, the row-level `as_of` result for
  every k in the horizon is identical row by row; for an immutable-append table it holds beyond
  the reproducibility horizon. A table written by physical UPDATE or DELETE is refused at
  contract compile unless declared a derived table with no row-level `as_of` and bounded by the
  reproducibility horizon. A zipper implemented by appending a closing version with a new
  `known_from` is immutable append and is not refused. Compliance deletion is the single
  exception: that period's `as_of` returns a deleted marker, kept in a non-expiring registry or
  tombstone table, with an audit event; physical deletion passes the retention rule and legal
  hold and is audited.
- **Single-writer consistency.** Mutable tables (zipper, dimensions, partition replace) have one
  writer, the platform's controlled writer. It holds catalog writer credentials per catalog and
  validity; user pipelines, kit adapters and compiled output never hold them. Before committing
  it validates alias, pin, classification and approval. It serialises one checked scope (dataset
  × business day or partition) with a lease whose TTL is longer than the Pod termination grace
  period, or a closed window. Append tables admit several writers by idempotency key; one table
  is never both append and partition-replace. A guard row on the mutable table being written
  compares the last published verdict digest inside the transaction; it is a backstop only,
  because DuckLake's conflict detection is table-level and cannot stop an earlier committer from
  publishing a stale verdict. A retry is a new materialization attempt started by the
  orchestrator, which re-runs the check and compares against the last published verdict. The
  orchestrator's concurrency limit is scheduling, not a safety boundary.
- **Known repository defects this contract replaces.** The zipper merge (`zipper.py:130-211`)
  compresses valid time and knowledge time onto one axis; `normalize.py:69`; the fabricated
  ingest timestamp (`multi_source.py:143`) pinned by `test_multi_source.py:90`; the order-
  dependent tie-break `>=` (`multi_source.py:73`); and the declared but unread `late_policy`,
  quality checks, `legal_hold` and `retention_days`.

### 6. Identity, authorization and governance

- **Principals.** One OIDC identity; four kinds: a person; a workload run (Kubernetes
  ServiceAccount exchanged to OIDC, identity per run); a service account (a separate OIDC client
  per function); and an agent, an independent workload principal that carries subject and actor,
  exchanges a narrowed token and never inherits a person's token. `RunContext` today has the
  business context only (`context.py:35-48`).
- **Policy as code.** A declarative list in Git: subject, action (`discover`, `read`, `write`,
  `export`, `correct`, `approve`, `waive`, `administer`), resource, conditions (purpose,
  environment, region, classification, licence, expiry) and obligations. A small projector
  compiles it to each native owner: catalog roles and grants, storage prefix policies, Kubernetes
  service accounts and RBAC, OpenMetadata roles and visibility, orchestrator launch and approval
  permissions, gateway routing, masking and export rules, and audit policy. Projector tests prove
  no drift between the policy list, the actual grants and the query result. No runtime
  general-purpose policy decision point is introduced.
- **Enforcement points.** Direct DuckDB to the lake: catalog role and read-only or read-write
  separation, with views or row-level security tested; direct access to object storage: prefix
  identity policy, a bucket default deny and short-lived credentials; query gateway: request
  identity, row and column filter, masking, purpose; OpenMetadata: its own roles, for existence
  and metadata visibility only; orchestrator: start, rerun, approval, delete and export
  permissions; correction and exception API: workload identity plus service owner approval;
  export products: a separate export principal under the licence and redistribution limits.
  Object storage and the catalog are physically closed: the bucket denies by default, a catalog
  reader role selects metadata only, the writer connection stays in the controlled writer. The
  static connection strings in `ducklake.py:91-100` remain the low-level API; deployment injects
  short-lived credentials.
- **Classification and licence.** Sensitivity is a lattice (public, internal, confidential,
  restricted) with least upper bound. Licence constraints are a per-key algebra, not a lattice:
  prohibitions (`forbid_export`, `forbid_redistribution`, co-location bans) combine by union;
  `allowed_purposes` and `region` by intersection; `max_retention` by minimum; classification by
  least upper bound; derived data inherits the inputs' constraints and then joins its own. An
  empty intersection or a co-location conflict refuses the derivation; it is never silently
  resolved or allowed by default. The contract compile checks it.
- **Sensitive domains.** `lake_core` for unrestricted data; a second catalog for a second
  retention horizon when measured; a separate `lake_restricted_*` catalog on demand when law,
  contract, invisibility of existence, columns or samples, a separate writer, incomparable
  retention or cross-team agent delegation requires it. Several teams sharing market data and
  research is one tenant with classification and data-product owners; a Chinese wall splits the
  catalog. OpenMetadata visibility at 2.1.1 is untested (2.0.8 had two ViewAll roles).
- **Responsibility separation and waivers.** The submitter never approves their own sensitive
  revision or exception. A waiver object has scope (dataset, rule, partition or pool), owner,
  reason, approver, approval time, expiry and compensating control; the orchestrator reads only
  unexpired matching waivers; expiry restores the block; an extension is a new approval event;
  licence, security and redistribution limits are not waivable by an ordinary data admin.
- **Audit.** A minimal event: event id, occurred and recorded times, subject, actor,
  acting-on-behalf-of, authentication method, action, resource type, dataset id, physical binding,
  alias and version, run id, pipeline IR hash, code version, parameters digest, input pins,
  output snapshot, read mode, knowledge cutoff, purpose, environment, region, allow or deny,
  policy version, decision source, matched rule id, obligations, result, reason code, approval id
  and exception id. No raw row values. The sink is append-only, outside the lake and Kubernetes,
  backed up on its own, unreadable to writers; across domains only a digest crosses. `audit.py`
  today is a local record (`audit.py:23-46`).
- **Evidence retention.** Decision evidence (verdicts, rule versions, input digests) is kept no
  shorter than the data query horizon and the licence requirement, whichever is longer; complete
  samples and reports may be shorter under the licence, with a deletion receipt; the run manifest
  is kept no shorter than the reproducibility horizon and the expiry guard reads it; a revision
  or waiver referenced by a verdict cannot expire while the reference exists. Evidence tables are
  append-only with row-level `known_from`, since catalog-level expiry cannot exempt one table.

### 7. Orchestration and quality

- **Boundary.** The orchestrator owns when, which partition and which cut, and the backfill
  budget; it holds a projection of the asset graph. The kit's contract and IR own the graph;
  the lake owns partition state, check results, approval records and revision tables; the
  gateway takes no part. CDC, time travel, PIT and the zipper are not orchestration capabilities:
  the orchestrator passes the batch, partition and cut; the contract and the lake decide
  semantics.
- **Minimal IR.** `AssetDecl` (dataset id, partitions, contract version, expected arrival, owner,
  classification, retention), `Materialization` (dataset, partition key, code version, input cut,
  parameters), `Cut` (a list of `(catalog, table, snapshot_id, commit_ts)` plus policy and pin
  expiry), `Check` (id, target, blocking, class: DQC, compare or reconcile, timeout, result
  table), `LatePolicy` (drop, reprocess, quarantine with a window; read by the kit step, not the
  orchestrator), `Retry` and `Approval`, `Backfill` (partition selection, budget, order),
  `Resource` (cpu, memory, queue, priority, ServiceAccount). Today only `pool` and `pool_slots`
  reach the adapter (`platforms/airflow.py:151-154`); `resource.cpu` and `resource.memory_mb` do
  not reach a Pod in either adapter, and Dagster's binding has neither.
- **Assets and repair.** Raw per source per partition → source-side DQC (blocking) → corrections
  applied to the source view → definition alignment and forward fill per source → compare by
  security pool or partition → curated on pass, quarantine with a difference list on fail.
  Compare runs the six checks: decimal recomputation at an absolute-difference threshold;
  coverage registration; the lag window; cross-table falsification; the target flip guard; and
  the check-write snapshot lock. A revision table is an asset by business key and version
  partition; materialising a revision makes a compare partition stale, declarative automation
  reruns it, and curated follows. A partition with a pending correction holds its gate at
  unknown; template generation, submission, compare pass and curated write are separate
  evidence, and a template or a submission is not acceptance. Fusion and preference rules are
  versioned configuration assets. Repair is re-materialization on the asset graph; the only
  human wait is a large-change release, gated by an approval record.
- **Run manifest (lake and registry).** Immutable fields: the full cut vector
  `(catalog, snapshot_id, commit_ts)`, `knowledge_cutoff`, `rules_as_of` and contract version,
  read mode, table digest (the digest of the `ducklake_list_files` list of `(path, size,
row_count)` for the snapshot), subject, actor, policy version and approval id. Evidence that
  must be point-in-time readable is copied into an immutable lake evidence table. The
  orchestrator's record of the cut must equal the manifest item by item.
- **Gate and unknown.** A gate is pass, block or unknown; unknown blocks; a backup's failure
  never degrades to a single source. A running unknown (missing check, timeout, exhausted retry)
  always blocks and is bounded by timeout or retry exhaustion. An expected unknown (no coverage
  registered, a registered no-event record, or a key not yet arrived within the lag window) may
  take a contract-declared replacement: compiled into the IR and read by the gate; the verdict is
  "no winner, insufficient evidence" and marked; the key is isolated, its value null, the finding
  recorded, not counted as pass, not a missing row and not a single-source degradation. Licence,
  security and redistribution checks may not declare one. A replacement is a versioned rule with
  an owner and a review date; a lapsed review returns to blocking for new verdicts only; changes
  go through contract review. An isolation record carries a pending deadline only for keys inside
  the lag window: the window's end by knowledge time (`ingested_at` or `known_from`), after which
  the key becomes abnormal missing and blocks; no-coverage and no-event records carry no deadline
  and are bounded by the rule's review date; an abnormal missing blocks at once. A waiver is
  the separate, out-of-contract, expiring exception of section 6.
- **Lead orchestrator (Candidate).** Dagster 1.13.x and Airflow 3.4.1 are compared on one slice
  with one blocking check and one revision: whether a missing upstream partition is expressible,
  the step count to rerun one partition of a middle asset pinning its cut and whether downstream
  recomputes by declaration, whether a failed check blocks only that partition's downstream,
  measured concurrency of a 30-partition backfill at budget 2, equality of the orchestrator's
  recorded cut with the lake manifest, and whether one partition run is one Pod with requests,
  limits and ServiceAccount. A chosen orchestrator also satisfies DR-0050's supported condition
  (one export pipeline on a real orchestrator). If Airflow is already operated in production,
  it is chosen with its conditions (partition query, KubernetesPodOperator projection, HITL
  landing in the lake). Temporal is out (entry condition: a persistent cross-day per-entity flow
  with human wait and compensation). Argo is only a projection adapter (entry condition: fan-out
  of hundreds of Pods, long suspend and a container DAG, and the IR can express fan-out). Airflow
  3.4 asset events are implicitly trusted across teams. The OSS authorization gap is open
  (Dagster's RBAC and SSO are Dagster+ features). The documented versions drift from `uv.lock`:
  `optional/_catalog/packages.py:76,95,220` names airflow 3.2.2, dagster 1.13.8 and prefect 3.7.4
  against 3.4.1, 1.13.33 and 3.9.8, and the Airflow stack tag derives from that catalog.

### 8. Resources, deployment and delivery

| Component                                                                                                | Owner                                         | Reason                                                           |
| -------------------------------------------------------------------------------------------------------- | --------------------------------------------- | ---------------------------------------------------------------- |
| Batch jobs, interactive query, gateway, orchestration control plane, OpenMetadata server, OTel Collector | Kubernetes                                    | Stateless or rebuildable; Pod-level resources and identity apply |
| Object storage                                                                                           | Outside Kubernetes, managed S3-compatible     | Historical availability must not depend on the batch cluster     |
| Lake catalog Postgres                                                                                    | Outside Kubernetes, managed, PITR             | Losing the catalog loses every snapshot                          |
| Orchestrator metadata database                                                                           | Outside Kubernetes, managed Postgres          | Same, and a separate instance from the catalog                   |
| OpenMetadata database and search engine                                                                  | Outside Kubernetes, managed                   | Official external dependencies                                   |
| Kafka (P2 only)                                                                                          | Managed, or a separate cluster                | Stateful always-on                                               |
| DolphinDB production cluster (Candidate)                                                                 | Independent Linux cluster, outside Kubernetes | Official HA deployment                                           |
| Stream runtime (P2)                                                                                      | Separate node pool                            | Always-on, isolated from batch                                   |

- **Queues and quotas.** `resource.queue` maps to a namespace or a LocalQueue: at least `daily`,
  `backfill` and `interactive`. Kueue admits per Pod and does not guarantee a workflow completes;
  `backfill.max_runs` is a concurrency limit, not a budget: rename it or add
  `backfill.budget_core_hours`, with a daily quota on the backfill queue below the priority of
  daily work. Spot takes only rerunnable, idempotent steps with no external side effect;
  publishing, the manifest's last write and catalog commits run on demand.
- **Memory and identity.** `resource.memory_mb` is both the Pod limit and the engine's
  `memory_limit`, the engine's no higher. ServiceAccounts are prebuilt per security domain and
  queue; a run carries a `run_id` label; Pods obtain short-lived credentials through the cloud
  workload identity; the kit declares `pipeline.ir.hash`, `run_id` and the expected identity
  name; issuance stays in deployment. Workloads outside Kubernetes also use OIDC.
- **Observability and audit confluence.** OTel Collector runs as a Deployment; its backend is
  external. OpenLineage events go to OpenMetadata (DR-0050). K8s audit logs, orchestrator events,
  catalog commit history and object-storage access logs flow into the independent append-only
  store.
- **Backup and restore.** Object storage versioning; PITR on the lake catalog and the
  orchestrator database; OpenMetadata database backup with a rebuildable index; a recurring
  drill restores catalog PITR plus object storage to a new environment and verifies snapshot
  readability and manifest checksums. The catalogue repository has no backup or restore guide.
- **Hot path and DolphinDB.** The five-second budget is 1.5 + 0.7 + 2.0 + 0.8 = 5.0 seconds with
  no slack (`operations/hot-path-sla-5s.md`); a batch orchestrator cannot carry it, so the
  always-on runtime is Guaranteed QoS, on its own node pool, not preempted, with a disruption
  budget. DolphinDB is a projection rebuilt from the lake row by row by a full scan; its gates
  are licence cost by HA topology, operations and upgrade, OIDC support, HA stream write
  deduplication and rate, and rebuild duration. Failing them, the hot path reads the lake's
  Parquet directly. The stream runtime is Candidate and absent before P2; CDC is micro-batched.
- **Kubernetes as substrate (Candidate, O4).** Replacing Kubernetes with a few machines loses
  Pod-level resource declarations, workload identity, queue quotas, spot preemption and rolling
  upgrades; the first two are hard requirements of unified authentication and resource
  governance, so Kubernetes is likely worth its cost once concurrency and resource spread are
  known. Unknown: real volume and retention, concurrency, GPU need, DolphinDB licence, managed
  Kubernetes and whether five seconds is a real requirement. Cold and hot tiering has no scheme
  yet (no multi-volume storage policy; `DATA_PATH` is immutable; a hot-layer rebuild scans all).

## Decisions

### Accepted decisions

| ID  | Decision                                                                                                                                                                                                                                                                                                                               | Why                                                                                                                                                | Trade-off                                                                                                                 |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| A1  | Open-format lake on object storage is the one historical authority; DolphinDB is a rebuildable projection                                                                                                                                                                                                                              | One authority; open format, snapshot and row-level time travel, multi-engine reads; two authorities need two-way replication and a conflict rule   | Gives up warehouse-first convenience; DolphinDB enters only after its gates; hot path may read the lake directly          |
| A2  | Two policy zones; namespaces are not boundaries; catalog is the only boundary; security domain hard axis, horizon second axis; one catalog first with declared split rules                                                                                                                                                             | Authorization and retention differ by domain and horizon, not by layer; licence terms compile into the two axes                                    | A split costs one Postgres database, roles, prefix and PITR per catalog; the second horizon's commit rate grows snapshots |
| A3  | Archive frozen read-only, no new export, retirement when the last dataset is migrated and reconciled; registration Candidate and refused by default                                                                                                                                                                                    | Registration hands compaction and expiry the archive's files; a frozen archive keeps proof and consumer continuity                                 | Consumers must migrate; the archive needs reconciliation until retirement                                                 |
| A4  | Time contract: `ingested_at` and `known_from` on every table; optional provider time with basis; `finality` a version attribute; `fact_kind` × `temporal_shape`; read modes declared by contract; `rules_as_of` second axis                                                                                                            | One predicate answers "what did we know at k"; a fake time or one timestamp column cannot                                                          | Extra columns on every table; readers must declare the basis and mode                                                     |
| A5  | Zipper as immutable claims table plus as-of-k view; late events never rewrite published rows; `late_policy` read; published replay guarded by flip check                                                                                                                                                                               | Correct at every k; idempotent; batch and incremental paths share one derivation                                                                   | More storage for claims; a materialised version is a new publish step                                                     |
| A6  | Mutable tables single-writer by the controlled writer with lease or closed window; append tables multi-writer by key; guard row backstop only; retry is a new orchestrator attempt                                                                                                                                                     | A transaction gives atomicity, not freshness; table-level conflict cannot prevent a stale earlier commit                                           | Controlled writer is a new service with HA and capacity; publishes can be refused and rerun                               |
| A7  | Two horizons; expiry off until pin registry, keep-set job and shared lock exist; pinned fails closed; row-level as-of only on immutable-append tables; physical UPDATE/DELETE refused; compliance delete leaves a tombstone marker                                                                                                     | Expiry would otherwise delete the knowledge that answers an old cut; a silent fallback would lie                                                   | Short horizon forces materialisation; the tombstone registry never expires                                                |
| A8  | Nine domain objects; four fact shapes; claims, verdicts and versioned rules as data; corrections first-class; forward fill derived; coverage three-way; gate three-state; replacement bounded and never for licence, security or redistribution; waivers expire; no silent single-source fallback; pass-rate is not a gate             | A published value needs a verdict, an evidence trail and a reproducible rule version; a silent fallback hides a failed backup                      | More tables and rule assets; a rule change is a governed publish                                                          |
| A9  | One OIDC identity and four principal kinds; policy list in Git compiled to native grants; no runtime general PDP; closed bypasses; controlled writer holds writer credentials; classification lattice and licence per-key algebra; independent minimal audit; alias and binding separate                                               | Native engines enforce best; one declarative source removes drift; licence constraints need intersection, not a lattice                            | Projector and its tests must be built; OSS authorization gaps remain                                                      |
| A10 | One lead orchestrator; kit IR is the only source; lake owns state, checks and approvals; lake plus registry holds manifests; repair is re-materialization; historical availability independent of the batch cluster; resources reach the Pod; five-second path isolated; spot only for rerunnable steps; identity per domain and queue | The orchestrator owns when and which cut; the lake owns semantics and truth; a batch cluster must not be able to take history or the hot path down | Adapter work precedes a choice; resource projection is missing today; Kubernetes is Candidate until volume is known       |

### Candidate routes

| ID  | Candidate                                                                          | Gate that settles it                                                                                                                                                | If it fails                                                                                                                 |
| --- | ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| C1  | Lake format: DuckLake 1.1 with Postgres catalog, or Iceberg v3 with a REST catalog | T5' authorization, T3 scale, T1' expiry, T2' conflict, T4' archive; O3 first                                                                                        | If O3 requires row or column grants, per-table credentials, tamper-evident audit or multi-engine writes, Iceberg REST first |
| C2  | Consistency protocol: immutable claims, controlled writer, lease or closed window  | Corrected two-process barrier experiment (1,000 repeats: zero stale publishes, false-abort rate, commit latency on a 100,000-row difference); conflict combinations | Stronger serialisation or a narrower scope; expiry stays off                                                                |
| C3  | Lead orchestrator: Dagster 1.13.x or Airflow 3.4.1                                 | Six-item PoC plus one real export pipeline; O5 first                                                                                                                | If Airflow is already operated, Airflow with its conditions                                                                 |
| C4  | Kubernetes substrate and execution shell                                           | Partition-to-Pod isolation; memory limit equals engine limit; prefix-only writes; T-O1 to T-O3                                                                      | Without managed Kubernetes, single-node containers and concurrency limits                                                   |
| C5  | DolphinDB hot-path projection                                                      | Licence by HA topology, OIDC, HA write dedup and rate, rebuild scan duration                                                                                        | Hot path reads the lake directly                                                                                            |
| C6  | Stream runtime and CDC by stream                                                   | P2 only; P0 micro-batch                                                                                                                                             | Micro-batch only                                                                                                            |
| C7  | Archive zero-copy registration                                                     | T4' all pass and a dedicated never-expiring, uncompressed, no-orphan-cleanup catalog                                                                                | Archive stays frozen and unregistered                                                                                       |
| C8  | OpenMetadata 2.1.1 projection and agent read path                                  | Visibility retest; contract-to-OM field projection and its owner; agent OIDC principal through the gateway with limits and audit                                    | Metadata stays in the lake catalog; the agent reads only the gateway                                                        |
| C9  | Cold and hot tiering                                                               | DuckLake 1.1 has no multi-volume policy; options: object storage as `DATA_PATH`, two catalogs, cold Parquet list                                                    | Scale bound in T3 decides                                                                                                   |
| C10 | Automatic timestamp as-of interface                                                | Physical rule (`commit_ts ≤ t` nearest snapshot) versus knowledge rule (`known_from ≤ t`); cross-catalog vector; fail-closed                                        | Keep explicit snapshot pins only                                                                                            |

## Owner questions O2–O8

| ID  | Question                                                                                                                                                                      | Committee recommendation                                                                                                                               | Drafting default until answered                                                         | If the answer is the opposite                                                                                               |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| O2  | Initial valid-time and reproducibility horizons; deletion period and compliance method; default as-of basis; default `rules_as_of`                                            | Default platform `known_from` with a provider basis as its own read; `rules_as_of` follows k; horizons from the longest backtest window and audit need | The recommendation                                                                      | Short horizons: physical pins fail early, row-level as-of and materialisation carry; long: second horizon catalog           |
| O3  | Are table, column, row or purpose grants, per-table short-lived credentials, tamper-evident audit and multi-engine writes first-slice hard requirements?                      | Start on "no", confirm each item; no default before the PoC                                                                                            | "No", with catalog security domain, controlled writer, inlining off, statistics limited | Any yes: Iceberg REST PoC first; format no longer defaults to DuckLake                                                      |
| O4  | Kubernetes boundary (stateful components in or out), managed Kubernetes, real volume, cold/hot boundary, five-second need, GPU                                                | Stateful external or managed; compute and control plane in Kubernetes; give estimates first                                                            | The recommendation                                                                      | Stateful in Kubernetes: dedicated node pool, PDB, backup and PITR drills; far smaller volume: Kubernetes and Kueue may drop |
| O5  | Production Airflow use, on-call, multi-team isolation (same question as O6), human-wait approval UI, PoC scope and deadline; does the DR-0053 week count as Dagster evidence? | Fair PoC on the six items first; if Airflow is already operated, choose Airflow by its own conditions                                                  | Fair PoC                                                                                | Airflow operated: choose Airflow, add partition query, KPO projection and HITL landing                                      |
| O6  | Identity provider, multi-team isolation, sensitive data, classification and licence owners                                                                                    | Single tenant, single identity provider, restricted data in its own catalog; classify conservatively                                                   | The recommendation                                                                      | Strong multi-tenancy: split catalogs and namespaces by team; controlled writer per domain                                   |
| O7  | Rewrite DR-0059 or open DR-0060; disposition of the untracked Change                                                                                                          | Rewrite 0059, rewrite the Change (done by this Change)                                                                                                 | Rewrite 0059                                                                            | New 0060: add a row for 0059 saying why empty, do not remove the row                                                        |
| O8  | PoC budget, owner and deadline; DolphinDB licence; agent query scope                                                                                                          | C1, C2 and C3 first, in two to three weeks; no DolphinDB licence pre-approved; minimal read-only gateway for the agent                                 | The recommendation                                                                      | No DolphinDB budget: hot path reads the lake; larger agent scope: a first-class Change before P1                            |

## Unverified items and proof gates

| Item      | What is unverified                                                                                                                                                                                                    | Settled by                                                             | Bounds                                                           |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- | ---------------------------------------------------------------- |
| T1'       | Expiry, pins and restore: `cleanup_all` matches object storage; pin and expiry race share one advisory lock; restore drill                                                                                            | PoC                                                                    | A7, expiry                                                       |
| T2'       | Table-level conflict combinations on Postgres: append/append, delete+insert, update/update, partition replace; transaction retry orphans                                                                              | PoC                                                                    | A6, C2                                                           |
| T3        | Snapshot scale: about 288 thousand snapshots a day at 200 datasets per minute; one million in 3.5 days; old file versions                                                                                             | Measurement                                                            | C9, second horizon, second catalog                               |
| T4'       | Archive registration gate: compaction, expiry plus cleanup, orphan cleanup, checksum, duplicate registration                                                                                                          | PoC (not run; default no)                                              | C7                                                               |
| T5'       | Catalog authorization boundary: reader role, prefix isolation, inlining row and column statistics readable from the catalog, `skip_stats_columns` version and full suppression                                        | PoC (measured on a DuckDB file catalog; Postgres reader role untested) | C1, A2, C1 conditions                                            |
| E1        | Zipper late-event failing test and the corrected two-process barrier experiment                                                                                                                                       | Failing test first, then experiment                                    | A5, C2                                                           |
| E2        | `table_changes` boundaries (both ends inclusive, verified on the functional API only; the view form failed in the PoC) and zero-match DELETE                                                                          | Boundary test; retest the documented example                           | A5; write-after-check must not rely on it before the test passes |
| E3        | OpenMetadata 2.1.1 visibility (2.0.8 had two ViewAll roles)                                                                                                                                                           | Retest                                                                 | A9, C8                                                           |
| E4        | OSS orchestrator authorization (Airflow 3.4.1 auth manager documented; Dagster RBAC and SSO are Dagster+ features)                                                                                                    | PoC                                                                    | A10, C3                                                          |
| E5        | DuckLake 2.0 roadmap (roles and access control, protected snapshots, REST API)                                                                                                                                        | Release review                                                         | C1 conditions                                                    |
| E6        | Cold and hot tiering; automatic timestamp as-of between two snapshots; OpenMetadata projection owner; agent identity; audit storage capacity                                                                          | Design and PoC                                                         | C9, C10, A9                                                      |
| E7        | Conflict measurements' independent rerun; `primary_ingest` claim in the target-architecture test                                                                                                                      | Rerun / read the test                                                  | A10, C2                                                          |
| I1–I6     | Infrastructure acceptance: memory reaches Pod; kill a spot Pod and rerun yields one identical commit; restore drill; prefix-only write refused; trace and OpenLineage run cross-reference; backfill over quota queues | P0 acceptance tests                                                    | A10, C4                                                          |
| T-O1–T-O3 | One IR exported to the chosen orchestrator with a 200-partition backfill, one full-scan job and one human release; spot Pod kill; OpenMetadata stays the one map                                                      | Orchestrator proof                                                     | C3, C4                                                           |

## Risks / Trade-offs

### Migration risks and drift

The design reverses `data-platform`'s MUSTs (DolphinDB as the only
primary system of record; SeaTunnel as the primary ingest) and the tests that pin them
(`target_architecture.py`, `test_target_architecture.py`), and it stops archive export. The
target architecture has four membranes and no orchestrator membrane, and its image tag pins
Python 3.12 against the 3.14 floor. The adapters' catalog versions drift from `uv.lock`.
`normalize.py:69` becoming mandatory is a breaking change for callers. `test_multi_source.py:90`
pins the fabricated ingest time. `tests/integration/di_effect_data/test_ducklake_conflict.py` is
skipped by an environment variable, so whether the concurrency requirement runs in the default
check is unproved. Declared but unread keys (`late_policy`, quality checks, `legal_hold`,
`retention_days`) are policy debt.

### Change sequence

Each Change carries its own spec deltas and acceptance.

| Order | Change                                                                                                                                                                                                  | Depends on          | Falsifiable acceptance                                                                                                                                                       |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1     | Record and specs: this record; `data-platform` MUST and fusion and quality deltas; `archive-lake` freeze delta; target architecture and tests                                                           | O1 (done)           | Specs and tests pass; old MUSTs no longer in force; README row matches the record                                                                                            |
| 2     | Time contract and zipper: three time layers; claims plus derived view; fix `normalize.py:69`, `multi_source.py:143` and `:73`; `late_policy` reader; `REQ-PIT-001` two reads and late-event scenarios   | 1                   | Late events never invert; old k reads old state; merge equals apply; no fabricated time                                                                                      |
| 3     | Domain and contract: merged `DatasetContract`; instrument, alias, issuer, calendar, source and licence; claims, verdicts, evidence; one daily dataset with two-source compare, block, correction, rerun | 1, 2                | Two sources compared at one knowledge cutoff; conflict blocks; correction rerun passes; old k reads old value                                                                |
| 4     | Run manifest, cut, pin and expiry: pin registry, keep-set, shared lock; `research-lake` delta; fail-closed pinned read; T3 baseline                                                                     | 2                   | Pinned read of an expired snapshot fails; row-level as-of still answers; missing cross-catalog pin fails                                                                     |
| 5     | Orchestration and resource projection: IR `AssetDecl`, `Cut`, `Check`, `LatePolicy`, `Resource`; adapters; cpu and memory to the Pod; orchestrator proof; Kubernetes shell proof                        | 3                   | One export pipeline runs on a real orchestrator; a partition Pod carries requests, limits and a service account; backfill stays in budget                                    |
| 6     | Identity and OpenMetadata: policy list, principals, controlled writer, audit schema and confluence, prefix write, OpenMetadata projection, minimal agent read gateway; DR-0051 and guide edits          | 3 (parallel with 5) | A reader sees only allowed tables; direct bucket read refused; an over-reaching write refused; audit finds subject, actor, purpose, policy version, read mode and pin vector |
| 7     | Archive handover and factors: read-only mount and reconciliation, export stopped, retirement condition verified; `research-factors` delta                                                               | 3, 4                | Reconciliation digest equal; archive files' inode and SHA-256 unchanged; factors recompute on input pin change only                                                          |
| 8     | P1 and P2: CDC micro-batch, cross-table falsification, flip guard, rule replay, second catalog and cross-catalog pin; stream runtime, hot path, DolphinDB projection, cold/hot migration, factor scale  | 2–7                 | The comparison acceptance scenarios; I7–I12                                                                                                                                  |

### First slice (P0)

The record and specs; the time contract and zipper; domain identity and
contracts; claims-verdict-evidence with one end-to-end daily dataset (both-source compare, block,
correction, rerun); run manifest, cut, pin registry, keep-set and T3 baseline; minimal identity,
audit schema and resource projection to the Pod; archive freeze verification. I1, I4 and I5 join
the orchestration and projection step; I2, I3 and I6 stay in P0.

### Spec deltas

`data-platform`: reverse the two MUSTs and the timestamp-merge fusion MUST;
add time contract, late-event, quality gate and target-architecture changes. `archive-lake`:
freeze, stop export, retirement condition, no registration. `research-lake`: catalog as
authorization and retention boundary, multi-catalog, inlining off, expiry, pin and keep-set,
append and mutable writers, cross-catalog pins, read modes. `research-factors`: source pin
vector and digest, factor version, commit per batch. A governance capability (in `data-platform`
or new): policy list schema, four principal kinds, controlled writer, classification and licence
algebra, audit fields, expiration of waivers, controlled export. Pipeline IR and contract
specs: merged `DatasetContract` and the minimal IR.

## Verification

This Change is record-only (`skip_specs: true`): `openspec validate --all --strict --json`
passes for the tree and the Change; `ethos lane format --check` reports no drift on the changed
Markdown files; the repository's documentation checks and the relevant unit checks pass. A task
is ticked only after its condition holds. Behavioural acceptance of every decision lands with the
implementing Changes above.
