## MODIFIED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not as unbounded query documents.

#### Scenario: agentic workflow metrics use a bounded Chronicle window

- GIVEN `var/system/chronicle.jsonl` contains append-only task and lease facts
- WHEN agentic workflow weekly metrics summarize task throughput
- THEN the metrics reader MUST use a row+byte-bounded Chronicle tail window through the canonical
  JSONL helper
- AND the generated metrics artifact MUST retain the selected row limit, byte limit, sampled row
  count, source stream, and repo-relative Chronicle path
- AND the metrics path MUST NOT scan the full Chronicle stream just to produce routine agent-facing
  evidence
