# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not as unbounded query documents.

#### Scenario: tail windows bound both rows and bytes

- GIVEN an append-only JSONL stream contains large rows that can exceed prompt-sized context when
  read as a row-count-only tail window
- WHEN an agent-facing evidence consumer reads recent JSONL rows
- THEN the consumer MUST constrain both the maximum row count and the maximum bytes read from the
  tail of the file
- AND partial prefix rows created by the byte boundary MUST be discarded rather than parsed as
  evidence

#### Scenario: bounded queries avoid full stream materialization

- GIVEN an MCP, policy timing, Chronicle runtime, or workflow metrics query needs only recent,
  matching, or aggregate rows
- WHEN the query reads an append-only JSONL stream
- THEN it MUST use a streaming or row+byte-bounded tail read path
- AND it MUST NOT require loading the entire stream into memory before filtering

#### Scenario: remote CI evidence consumes bounded JSONL rows directly

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the file grows beyond the generic small-file scan threshold
- WHEN `di-effect repo opportunity skill-scan` evaluates that approved stream
- THEN it MUST parse a row+byte-bounded recent row window through canonical JSONL mapping helpers
- AND it MUST NOT reconstruct the full JSONL stream as a prompt-sized text document before
  classifying the remote CI posture

#### Scenario: Chronicle skill evidence uses bounded row projection

- GIVEN the local Chronicle fact stream exists at `var/system/chronicle.jsonl`
- AND recent Chronicle rows include generic skill-discovery gap prose or an explicit missing-skill
  marker
- WHEN `di-effect repo opportunity skill-scan` mines retained execution evidence
- THEN the scanner MUST parse a row+byte-bounded recent Chronicle row window through canonical JSONL
  helpers
- AND it MUST project only compact text-bearing Chronicle fields before classifying skill evidence
- AND it MUST NOT reconstruct the full Chronicle JSONL stream as a prompt-sized text document

#### Scenario: skill opportunity report audits JSONL storage posture

- GIVEN `di-effect repo opportunity skill-scan` builds its report
- WHEN JSONL files exist under approved runtime evidence roots
- THEN the report MUST include a read-only evidence storage audit
- AND the audit MUST record stable size class, stream role, query strategy, status, and recommended
  action
- AND the audit MUST record the bounded tail byte limit used for JSONL sample inspection
- AND exact file size and bounded tail-sample size MUST be preserved for actionable projection
  candidate rows rather than for every routine append-only stream
- AND the audit MUST skip cache, temp, test, and virtualenv residue
