# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not as unbounded query documents.

#### Scenario: bounded storage posture stays stable across routine appends

- GIVEN a known append-only stream such as policy timing history has a declared bounded reader
- WHEN new rows are appended without changing the stream's storage class or projection posture
- THEN the skill opportunity report MUST keep the same bounded storage posture
- AND `skill-scan --check` MUST NOT fail solely because exact byte counts, tail row counts, or tail
  sample byte counts changed

#### Scenario: exact storage metrics stay scoped to projection candidates

- GIVEN a large unclassified evidence JSONL stream has no declared bounded reader or projection
- WHEN the skill opportunity report audits JSONL storage posture
- THEN the resulting projection candidate row MUST preserve exact file size and bounded tail-sample
  size for owner follow-up
- AND known bounded stream rows MUST use stable size classes instead of exact volatile counters
