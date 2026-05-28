## MODIFIED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not as unbounded query documents.

#### Scenario: skill opportunity report exposes row and byte sample limits

- GIVEN `di-effect repo opportunity skill-scan` builds its Markdown report
- WHEN JSONL files exist under approved runtime evidence roots
- THEN the report MUST include the configured tail sample row limit
- AND the report MUST include the configured tail sample byte limit
- AND known bounded streams MUST remain summarized by stable size class and bounded reader strategy
  rather than volatile exact row counters
