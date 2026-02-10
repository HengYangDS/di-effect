# 17 Closeout and Next Steps

## 17.1 External System Integration Map

Goal: define the boundary of DolphinDB integrations within the quant platform.

Typical integrations:

- Messaging/streams: Kafka -> stream tables -> engines/subscriptions.
- Object storage: cold archive, batch export/import.
- Research env: Python/Java/C++ SDKs + JDBC/ODBC.
- Training systems: AI DataLoader as the training data entry point.

Principles:

- Inputs must be idempotent; outputs must be traceable.
- External systems must emit lineage and audit events.

## 17.2 High-Concurrency Query Isolation

Goal: protect critical paths under multi-user load.

Recommendations:

- Separate research and production query pools.
- Hot path queries use serving tables/materialized views.
- Limit cross-table joins and queries without partition pruning.

Notes:

- Concurrency and quota policies align with data contracts.
- Critical queries are templated and registered.

## 17.3 Configuration Baselines and Parameter Templates

Goal: standardize reusable configuration baselines.

Dimensions:

- Streaming: `windowSize`, `step`, `acceptedDelay`, `watermark`.
- Storage: replica count, compression, hot/cold tiering.
- Runtime: pool isolation, batch/stream priorities.

Notes:

- Bind configs to business scenarios; avoid one-size-fits-all.
- Changes require canary rollout and regression.

## 17.4 Pitfall Checklist

Common issues:

- Over-fragmented partitions causing metadata pressure and query degradation.
- OLAP used for high-update workloads, lowering write efficiency.
- Mixed high-concurrency queries with batch jobs inflating P99.

Mitigations:

- Use PKEY or in-memory tables for update-heavy data.
- Align partitions with query patterns before write patterns.
- Isolate critical paths with dedicated pools.

## 17.5 Conclusion and Closeout

Key conclusions:

- DolphinDB is strong for unified batch/stream and time-series + OLAP workloads.
- Success depends on partitioning, batch/stream parity, and governance loops.
- Governance templates live in the platform research docs and enable full operations.

Next step:

- Validate SLA and consistency with a minimal POC evidence pack (see 7.5, 9.1).
- Freeze partition and engine templates before production canary.

## 17.6 Roadmap and Milestones

Goal: convert evaluation into an executable rollout plan.

| Phase | Goal | Key deliverables | Gate |
| --- | --- | --- | --- |
| Phase 0 - Assess and Design | scope and baselines | data inventory, SLA, license decision | scope frozen |
| Phase 1 - POC | capability validation | POC evidence pack, benchmarks | see 7.5, 9.1 |
| Phase 2 - Pilot | small production | HA/monitoring/access ready | L1/L2 meet targets (see 7.5) |
| Phase 3 - Scale | scaled operations | multi-tenant, cost, runbooks | governance loop (see platform governance 4.7, 6.7) |
| Phase 4 - Optimize | value maximization | ROI and performance tuning | KPI targets |

Note: phases are internal adoption gates; see the topic README for scope and status guidance.

Dependencies:

- Upstream data quality and availability guarantees.
- Resource pools and cluster capacity provisioned.
- Governance templates applied from platform research docs.

Notes:

- Each phase ships auditable evidence and a rollback path.
- If gates fail, return to remediation before advancing.

## 17.7 Phase 1 POC Execution Checklist

Goal: validate DolphinDB capability, SLA, and consistency with a minimal closed loop.

Steps:

1. Scope freeze: select 1-2 critical paths (tick -> minute -> serving).
2. Data prep: confirm `schema.version`, partition keys, and sample window.
3. Pipeline build: ingest -> clean -> aggregate -> publish.
4. Performance tests: throughput, P95/P99 baselines.
5. Consistency checks: batch/stream parity, PIT/replay alignment.
6. Reliability drills: subscription interruptions, patch, HA failover.
7. Evidence pack: generate auditable outputs (see 9.1).

Minimum acceptance:

- Use the quantified thresholds in 7.5; document deviations and waivers.

## 17.8 Phase 1 POC Evidence Pack (Compact)

- Use the evidence pack template in 9.1 as the canonical manifest.
- Package artifacts by `run_id` and window; attach checksums for audit.
- Bind all artifacts to `schema.version` and `run_id`.

## 17.9 Detailed Phase Plan (0-4)

Use this as the execution plan for the adoption phases in 17.6. It expands scope,
deliverables, and gates while keeping evidence and acceptance anchored to 7.5 and 9.1.

### 17.9.1 Phase 0 - Assess and Design

Entry criteria:

- sponsors and owners assigned with decision authority
- access to sample datasets and baseline infra information

Objectives:

- confirm scope, data inventory, and target workloads
- lock license scope, low-latency engine needs, and cost envelope
- define baseline schemas, partitions, and SLA targets

Scope:

- L1: select 1-2 critical paths (tick -> minute -> serving)
- L2: select 1 incremental enrich path
- L3: select 1 batch/PIT path
- integrations: confirm upstream feeds and downstream consumers

Deliverables:

- data inventory, dataset list, and ownership
- partition and engine templates (see 3.2, 3.8)
- POC plan, acceptance targets (see 7.5), and evidence pack checklist (see 9.1)
- rollback and upgrade strategy aligned to compatibility level

Gate:

- scope frozen, license decision made, and POC plan approved

Timebox:

- typical 2-4 weeks, depending on data access and procurement

### 17.9.2 Phase 1 - POC

Entry criteria:

- Phase 0 gate met and cluster provisioned
- sample data and pipeline scripts available

Objectives:

- prove L1/L2/L3 latency, correctness, and batch/stream parity
- validate mixed workload behavior and backpressure control
- generate auditable evidence pack

Scope:

- build end-to-end pipelines for selected L1/L2/L3 datasets
- run replay and patch flows for consistency verification
- test failure recovery, HA, and subscription resilience

Deliverables:

- POC pipelines and benchmarks
- evidence pack (9.1) with SLA, quality, lineage, and drill results
- POC report with risks and remediation plan

Gate:

- acceptance thresholds met (7.5) and evidence pack reviewed

Timebox:

- typical 2-4 weeks; see 7.8 for cadence

### 17.9.3 Phase 2 - Pilot

Entry criteria:

- Phase 1 gate met and POC risks addressed
- monitoring baselines and runbooks drafted

Objectives:

- limited production with HA, monitoring, and access controls
- implement governance templates and operational runbooks
- stabilize L1 hot paths under real traffic

Scope:

- 3-5 pilot datasets (2 L1, 2 L2, 1 L3)
- 2-3 consumer teams onboarded
- production-grade monitoring, alerts, and audit

Deliverables:

- HA for controllers, stream tables, and critical services
- data contracts, access roles, and audit pipelines
- runbooks and incident playbooks in place

Gate:

- L1/L2 targets met, availability and recovery drills pass
- governance and audit checks complete (see platform governance 4.7, 6.7)

Timebox:

- at least one full trading month or two release cycles

### 17.9.4 Phase 3 - Scale

Entry criteria:

- Phase 2 gate met and pilot KPIs stable
- cost baseline and error budgets defined

Objectives:

- expand dataset coverage and multi-tenant operations
- automate metadata, lineage, and cost tracking
- enforce query isolation and resource governance

Scope:

- scale to 20-50 datasets with tiered access
- introduce automation for onboarding and data map updates
- strengthen cost controls and capacity planning

Deliverables:

- standardized templates for schemas, jobs, and SLA dashboards
- multi-pool isolation with quotas and query governance
- automated backfill and replay workflows

Gate:

- error budgets stable, cost per dataset tracked, and SLAs sustained

Timebox:

- milestone-driven; exit when automation and SLA stability are proven

### 17.9.5 Phase 4 - Optimize

Entry criteria:

- Phase 3 gate met and KPI targets defined

Objectives:

- maximize ROI via tuning, consolidation, and advanced features
- reduce cost and improve performance under peak demand

Scope:

- optimize partitioning, storage tiers, and query patterns
- evaluate CEP/VectorDB/TextDB for targeted use cases

Deliverables:

- optimization roadmap and measurable KPI improvements
- deprecation and consolidation plan for unused datasets

Gate:

- KPI improvements sustained across two release cycles

Timebox:

- continuous, with quarterly ROI and performance reviews
