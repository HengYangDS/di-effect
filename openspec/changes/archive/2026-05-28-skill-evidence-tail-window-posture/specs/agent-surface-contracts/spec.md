## MODIFIED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not as unbounded query documents.

#### Scenario: skill opportunity report exposes large-stream tail-window posture

- GIVEN `di-effect repo opportunity skill-scan` audits a large known bounded JSONL evidence stream
- WHEN the report samples that stream with the configured row and byte limits
- THEN the storage audit row MUST expose a stable effective tail-window posture such as
  `row_limited`, `byte_limited`, or `complete_file`
- AND the Markdown report MUST render that posture beside the tail sample summary
- AND known bounded stream rows MUST NOT expose volatile exact sampled row counts or exact sampled
  byte counts
- AND projection candidate rows MUST continue to preserve exact file size and bounded tail-sample
  size for owner follow-up
