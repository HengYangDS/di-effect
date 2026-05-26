# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not as unbounded query documents.

#### Scenario: skill opportunity report audits JSONL storage posture

- GIVEN `di-effect repo opportunity skill-scan` builds its report
- WHEN JSONL files exist under approved runtime evidence roots
- THEN the report MUST include a read-only evidence storage audit
- AND the audit MUST record file size, bounded tail-sample size, stream role, query strategy,
  status, and recommended action
- AND the audit MUST skip cache, temp, test, and virtualenv residue

#### Scenario: known append-only evidence streams remain bounded

- GIVEN a known append-only stream such as Chronicle, remote CI pipeline evidence, hook timing
  events, policy timing history, or MCP events grows beyond the small-file threshold
- WHEN the skill opportunity report audits JSONL storage posture
- THEN the stream MUST be classified by its known bounded reader strategy
- AND the report MUST NOT create a live skill opportunity solely because that known stream is large

#### Scenario: unclassified large evidence JSONL routes to existing owner

- GIVEN a large unclassified JSONL stream exists under `var/evidence`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST emit an `evidence_existing_skill` opportunity for
  `di-effect-skill-portfolio-governance`
- AND the row MUST preserve the source path, file size, bounded tail-sample size, and missing
  bounded-reader/projection detail
- AND the row MUST NOT create a new skill or require a new datastore before the stream owner is
  classified

#### Scenario: parser speed does not override storage shape

- GIVEN evidence storage audit finds large JSONL streams
- WHEN the scanner renders storage guidance
- THEN it MUST preserve the policy that optional `orjson` can only enter through canonical JSON
  helpers after profiling evidence
- AND it MUST distinguish parser speed from storage/query shape, bounded reads, and projections
