---
subject: di-effect:decision:dolphindb-owner-answers
role: decision
state: canonical
decision_id: DR-0082
decision_status: accepted
date: 2026-12-26
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
  updated_by: DR-0087
---

# DR-0082: Owner Answers on the DolphinDB Licence, Time Contract, Governance and Remaining Open Items

## Context

DR-0060 and the records that followed it left a list of items to the owner: the DolphinDB
licence and HA billing (DR-0077, DR-0078, DR-0080, DR-0081); the initial valid-time horizon,
the compliance-deletion period and the default as-of basis (DR-0059, DR-0078); the Kubernetes
boundary and data volume; production Airflow use, on-call, human-wait approval interfaces and
the proof scope; the identity provider, multi-team isolation and sensitive data; the proof
budget and the agent query scope (DR-0060); the ClickHouse full replacement stack (DR-0064);
the resources the unproven items need (DR-0077, DR-0080, DR-0081); the HASH column of the
second COMPO level (DR-0078); and the cold-to-hot warm-back (DR-0080, DR-0081). On 2026-12-26
the owner answered these items in a dedicated session, and said on 2026-12-26 (20:25 CST)
that the resources for the unproven items exist but will be provided later: "这些有，但晚点
做。你先做其他的". The resource item is therefore deferred with the resources available.

## Decision

**The owner answered all twelve pending items: the licence is covered by existing
procurement and a trial or official licence is used; the valid-time horizon is permanent; the
compliance-deletion period is deferred; the default as-of basis is the platform's known_from;
Kubernetes runs only stateless and batch components at the DR-0078 data volume; the
orchestrator choice and on-call are deferred while no human-wait approval interface is needed
and proofs stay per gate; a new OIDC provider serves a first phase with multi-team isolation
and without sensitive data; the proof budget is the existing ETHOS budget and an agent reads
only published products; the ClickHouse replacement stack stays a fallback; HASH(SYMBOL) is
kept; and no dedicated warm-back path is built. The resources for the unproven items exist
and are deferred to later.**

- **DolphinDB licence and HA billing.** The owner said on 2026-12-26: "我会先用试用或者正式，
  已经有采购", and confirmed that existing procurement covers a trial or official (enterprise)
  licence, with no separate purchase process. HA stream write rate, production HA and
  paid-licence billing stay unmeasured until that licence is in use; the licence decision no
  longer blocks them.
- **Initial valid-time horizon.** No expiry: valid-time history is kept permanently, matching
  the permanent reproducibility horizon of DR-0078. DR-0059 already keeps expiry off until a
  pin registry, a keep-set job and their shared lock exist.
- **Compliance-deletion period.** Deferred: no period is set until a compliance requirement
  applies. DR-0059's tombstone and audit rule stays in force.
- **Default as-of basis.** Reads default to the platform's `known_from`; the provider-based
  reading stays available on request and exposes its basis.
- **Kubernetes boundary and data volume.** Kubernetes runs stateless and batch components
  only, the orchestrator and compute Pods; object storage, the catalog database and DolphinDB
  stay outside Kubernetes. The design data volume is the DR-0078 estimate: 6 to 10 billion
  tick events a day (22 to 37 GB uncompressed) and 2 to 5 GB of snapshots a day.
- **Orchestration, on-call, approvals and proof scope.** The lead orchestrator choice
  (Airflow or Dagster) and on-call ownership are deferred. No human-wait approval interface
  is needed: repair is re-materialization and approvals stay in the lake check results. Proof
  scope is per gate.
- **Identity, teams and sensitive data.** A new OIDC provider serves the four principal
  kinds. Multi-team isolation is required in the first phase (owner: "首期做下多团队权限吧").
  Sensitive data does not enter the first phase.
- **Proof budget and agent query scope.** Proofs use the existing ETHOS proof budget. An
  agent reads only published data products, under its own identity and audit.
- **ClickHouse replacement stack.** Not evaluated now; it stays a fallback under DR-0064's
  revisit conditions.
- **HASH column.** The second COMPO level keeps HASH(SYMBOL), with RANGE cutPoints on
  cumulative volume as the skew remedy.
- **Warm-back.** No dedicated path is built. Cold data is readable in place; when a rewrite
  or a hot copy is needed, the data is re-imported from the lake into a new table.
- **Resources for the unproven items.** Deferred to later: the owner has the resources (an
  OSS bucket and credentials, an HDD or real S3 bucket, a second host and a vendor quote) and
  said on 2026-12-26 (20:25 CST): "这些有，但晚点做。你先做其他的". The unproven items stay
  unmeasured until the resources are provided.

## Alternatives Rejected

- **Treating the deferred compliance-deletion period as permanent retention.** It stays
  open; no period is set and none is refused.
- **Treating the deferred resource item as refused.** The resources exist and are deferred
  to later.
- **Moving the second COMPO level to HASH(SEQ).** More even buckets break cross-table
  co-location; HASH(SYMBOL) stays and skew is handled with RANGE cutPoints.
- **Building a warm-back path.** Cold data is readable in place and the lake keeps the
  authoritative copy, so a needed copy re-imports from the lake.

## Consequences and Boundary

DR-0060, DR-0059, DR-0064, DR-0078, DR-0080 and DR-0081 are updated in part: each lists
DR-0082 under `relations.updated_by`, and the passage DR-0082 adds under Evidence and Revisit
carries "(Added to by DR-0082.)" with its link. The rest of those records stays in force. No
requirement, package or behaviour changes.

Still open: the HA stream write rate, paid-licence billing, a DolphinDB server on a second
host, a physical second host or wide-area network, the OSS cold volume, the HDD or real S3
cold latency and the scheduled hourly check stay unmeasured; the resources for the unproven
items are deferred to later; the compliance-deletion period, the lead orchestrator and
on-call stay deferred.

## Evidence and Revisit

The owner answered on 2026-12-26 in a dedicated session, and on 2026-12-26 (20:25 CST) said
of the resources: "这些有，但晚点做。你先做其他的". The Change
`dolphindb-owner-answers` records the answers. Facts read: DR-0059, DR-0060, DR-0064,
DR-0077, DR-0078, DR-0080 and DR-0081 in this directory.

Revisit when the owner provides the resources; when a trial or official licence is in use;
when a compliance requirement sets a deletion period; when the orchestrator or on-call is
chosen; or when another DR-0060 gate reports.

The identity item is taken up by [DR-0087](dr-0087-zitadel-oidc-multi-team.md): Zitadel is the
first-phase OIDC provider with one Organization per team, and the kit carries one team on
principals, rules, grants and audit records. (Added to by DR-0087.)
