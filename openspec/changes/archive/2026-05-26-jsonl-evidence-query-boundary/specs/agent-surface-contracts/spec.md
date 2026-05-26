## ADDED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not as unbounded query documents.

#### Scenario: large JSONL evidence keeps the latest bounded signals visible

- GIVEN a runtime evidence JSONL file grows beyond the generic small-file scan threshold
- WHEN skill evidence mining evaluates approved append-only evidence streams
- THEN it MUST inspect a bounded recent window rather than dropping the file entirely
- AND the opportunity report MUST include compact source details instead of embedding the full log

#### Scenario: bounded queries avoid full stream materialization

- GIVEN an MCP, policy timing, Chronicle runtime, or workflow metrics query needs only recent,
  matching, or aggregate rows
- WHEN the query reads an append-only JSONL stream
- THEN it MUST use a streaming or tail-bounded read path
- AND it MUST NOT require loading the entire stream into memory before filtering

#### Scenario: faster JSON parsing is optional and canonical

- GIVEN the optional `orjson` dependency is installed through the existing stdlib optional
  dependency registry
- WHEN repository JSON/JSONL parsing runs through canonical stdlib JSON helpers
- THEN it MAY use `orjson` for parsing
- AND it MUST preserve the standard-library fallback without introducing a second JSON API surface
