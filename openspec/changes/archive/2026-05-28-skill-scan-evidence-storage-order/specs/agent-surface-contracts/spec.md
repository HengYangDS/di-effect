# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not prompt-sized source documents, and MUST keep storage/query posture visible without introducing
new storage backends before evidence shows a concrete query need.

#### Scenario: bounded stream report ordering ignores routine exact byte changes

- GIVEN multiple known bounded append-only evidence streams are in the same stable decision size
  class
- WHEN routine appends change their relative exact byte sizes without changing storage class,
  bounded reader strategy, or projection posture
- THEN the skill opportunity storage audit MUST keep deterministic row ordering based on stable
  report posture and repo-relative path
- AND `skill-scan --check` MUST NOT fail solely because hidden exact byte counts changed the
  relative order of known bounded stream rows
