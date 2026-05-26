# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not as unbounded query documents.

#### Scenario: bounded size classes use decision thresholds

- GIVEN a known bounded append-only evidence stream receives routine small appends
- WHEN the append does not change the stream's large/projection posture
- THEN the skill opportunity storage audit MUST keep the same decision size class
- AND the audit MUST NOT use small prompt-size buckets as tracked posture for known bounded streams
