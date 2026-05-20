# Spec: Quant Platform Final Target

---

## Subject: quant-platform-final-target

---

## ADDED Requirements

### Requirement: DolphinDB Primary System Of Record

The data platform MUST treat DolphinDB as the only primary warehouse and the only primary system of
record on the selected quant-platform target path.

#### Scenario: dolphindb is primary sor

- GIVEN a platform workload lands into the selected quant data architecture
- WHEN the workload needs canonical ODS, PIT, DWD, DWS, or serving-state storage
- THEN the canonical state MUST live in DolphinDB
- AND object storage or file storage MUST remain archive, replay, or interchange surfaces only

### Requirement: SeaTunnel Primary Ingest Plane

The data platform MUST use SeaTunnel as the primary ingest and CDC system, with Zeta as the default
engine, Flink as the bounded fallback engine, and Debezium bounded to compatibility ingress only.

#### Scenario: seatunnel is primary ingest plane

- GIVEN a source requires snapshot or CDC ingestion
- WHEN the platform defines the governed mainline runtime for that ingest path
- THEN it MUST compile or project to SeaTunnel with an explicit engine profile
- AND the default engine profile MUST be `zeta` for new platform work
- AND the `flink` profile MAY be used only when an existing Flink estate, advanced stream/state
  processing requirement, or a validated Zeta connector or feature gap justifies it
- AND Debezium MAY appear only as a bounded compatibility ingress rather than a parallel primary
  runtime

### Requirement: External Compute Roles

The data platform MUST assign non-overlapping roles to Arrow, Polars, Ray, and Dask.

#### Scenario: arrow polars ray dask roles are not peers

- GIVEN maintainers define external compute or interchange boundaries
- WHEN they choose among Arrow, Polars, Ray, and Dask
- THEN Arrow MUST act as the interchange ABI
- AND Polars MUST act as the local external compute engine
- AND Ray MUST act as the optional distributed external Python compute plane
- AND Dask MUST remain compatibility-only rather than a new first-party center
