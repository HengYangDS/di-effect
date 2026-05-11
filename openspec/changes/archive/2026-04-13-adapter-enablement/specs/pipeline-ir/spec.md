# pipeline-ir Specification

## Purpose

Define a deterministic, engine-agnostic Intermediate Representation (IR) for data pipelines to
enable cross-engine execution and audit-grade governance.

---

## ADDED Requirements

### Requirement: Deterministic Pipeline Encoding

The Pipeline IR MUST use a stable encoding format (e.g., JSON or Protobuf) that ensures bit-for-bit
identity for identical pipeline semantics.

#### Scenario: Stable Hashing

- Given a pipeline definition
- When encoded into IR multiple times with identical inputs
- Then the resulting CAS hash MUST be identical.

### Requirement: Mandatory Audit Envelope

Every IR emission MUST be wrapped in an Audit Envelope containing mandatory governance fields
(origin, timestamp, schema version).

#### Scenario: Audit Trail Generation

- Given an IR emission event
- When the audit envelope is constructed
- Then it MUST include the 'cas_hash' of the payload and 'governance_stage' metadata.

### Requirement: Substrait-Based Logical Query IR

Relational steps within the Pipeline IR MUST use a subset of the Substrait logical plan
specification.

#### Scenario: Relational Step Translation

- Given a SQL-based pipeline step
- When translated to Query IR
- Then it MUST represent join/filter/project operations using Substrait-compatible nodes.
