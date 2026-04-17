# Spec: Data Platform Multi-Source Fusion and CDC

---

## Subject: multi-source-fusion

---

## ADDED Requirements (cdc-pit-consistency)

### Requirement: REQ-FUSION-001

The platform MUST support multi-source fusion.

#### Scenario: verify-source-fusion

- When data is extracted from multiple disparate sources.
- Then the platform MUST support deterministic fusion by common keys.
- And the fusion result MUST include provenance metadata.

---

## Subject: cdc-pit-consistency

---

## ADDED Requirements

### Requirement: REQ-PIT-001

The platform MUST support point-in-time recovery.

#### Scenario: recover-point-in-time

- When a series of CDC events are recorded in the chronicle.
- Then the platform MUST be able to recover the state of any dataset at a specific PIT.
- And the recovered state MUST match the expected state at that timestamp.
