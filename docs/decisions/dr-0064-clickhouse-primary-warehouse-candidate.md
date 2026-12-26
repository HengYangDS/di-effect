---
subject: di-effect:decision:clickhouse-primary-warehouse-candidate
role: decision
state: canonical
decision_id: DR-0064
decision_status: accepted
date: 2026-12-20
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0061
  updated_by: DR-0082
---

# DR-0064: ClickHouse as a Primary Warehouse Candidate When DolphinDB Is Not Used

## Context

DR-0061 read the owner's question of 2026-12-19 as whether ClickHouse could stand as a same-gates
fallback for DolphinDB's OLAP layer only, and scoped its answer to that interval. On 2026-12-20
the owner corrected that reading: the question is ClickHouse as a primary warehouse candidate when
DolphinDB is not used, and its essence is what the complete optimal full-replacement overall
solution is if DolphinDB is not used. This record replaces that scope in DR-0061; DR-0061's
assessment of ClickHouse, DR-0062's measurements and DR-0063's bridge stay in force.

## Decision

**The question is the complete replacement stack, with ClickHouse as the primary warehouse
candidate.** When DolphinDB is not used, the decision is not ClickHouse in place of the OLAP
interval alone: it is the optimal complete stack that covers every role DR-0060 gives DolphinDB.
Those roles are the first landing of minute-frequency and higher data with stream compute and
replay (Orca stream graphs), the column-store OLAP role over long-period aggregates and wide daily
or financial tables, the OLTP and latest-value state role, IOT, text and vector retrieval, the
PKEY partial-column update table, HA stream tables and CDC, tiered storage, and the backtest and
serving path.

**ClickHouse covers the column-store OLAP role and not the rest.** DR-0061 finds that ClickHouse
has no stateful stream-graph runtime with replay, no HA stream-table entry, no general multi-table
transaction, and no OLTP, IOT, TextDB or VectorDB role. In the complete stack it is the primary
warehouse candidate for the column-store role; the roles it does not cover need other components,
or the roles themselves change. The gates DR-0061 named and DR-0062 measured still bound ClickHouse
as a candidate: Arrow speed and type fidelity, JWT/OIDC authentication on the edition deployed, the
read path from DuckLake, cross-host object-storage latency, HA and the licence.

**What stays in force.** DR-0061's facts about ClickHouse, DR-0062's loopback measurements and
DR-0063's Arrow-through-DuckDB bridge are unchanged; that bridge is the read path from the lake
into ClickHouse in this stack as well. DR-0060 stays in force while DolphinDB is in use.

## Alternatives Rejected

- **ClickHouse alone as the complete replacement for DolphinDB.** It has no stream-graph runtime
  with replay, no HA stream-table entry, no multi-table transaction and no OLTP, IOT, text or
  vector role (DR-0061); ClickHouse alone would drop those roles rather than replace them.
- **Keeping the question scoped to the OLAP interval only.** That was DR-0061's reading; the
  owner corrected it on 2026-12-20, and the unit of decision is the complete replacement stack.

## Consequences and Boundary

DR-0061 is updated in part: its scope sentences carry "(Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).)"
with their link, and its facts, DR-0062's measurements and DR-0063's bridge stay in force. No
requirement, package or behaviour changes; the `data-platform` specification still names DolphinDB
until the implementing Change lands.

Open to the owner: the complete replacement stack is not chosen here. It needs an evaluation of the
components that would fill the roles ClickHouse does not cover, and of their gates together with
ClickHouse's.

## Evidence and Revisit

On 2026-12-20 the repository owner corrected the reading of DR-0061: ClickHouse is the primary
warehouse candidate when DolphinDB is not used, and the essence of the question is the complete
optimal full-replacement overall solution if DolphinDB is not used.

Facts read: DR-0060, DR-0061, DR-0062 and DR-0063 in this directory.

Revisit when the complete replacement stack is surveyed or chosen; when a component for one of the
uncovered roles is evaluated; or when a DolphinDB gate changes the standing decision of DR-0060.

On 2026-12-26 the owner answered that the ClickHouse complete replacement stack is not
evaluated now and stays a fallback under this record's revisit conditions. (Added to by
[DR-0082](dr-0082-dolphindb-owner-answers.md).)
