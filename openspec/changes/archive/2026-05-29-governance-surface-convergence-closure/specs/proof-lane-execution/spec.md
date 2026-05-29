# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Evidence Storage Format Selection Is Bounded And Policy-Owned

Skill evidence storage audit MUST derive JSONL size thresholds, bounded tail windows, parser
dependency posture, and projection rules from format-selection policy.

#### Scenario: JSONL audit uses format-selection thresholds

- GIVEN evidence streams exist under the governed runtime artifact roots
- WHEN skill opportunity evidence storage audit evaluates JSONL files
- THEN the large-file threshold, tail sample row limit, and tail sample byte limit MUST come from
  `.config/tooling/repo/format_selection.toml`
- AND known append-only streams with bounded readers MUST remain bounded rather than becoming live
  skill opportunities solely because they grow

#### Scenario: parser dependency upgrades require benchmark evidence

- GIVEN maintainers consider adding or enabling an optional high-performance JSON parser such as
  `orjson`
- WHEN format-selection policy is evaluated
- THEN the policy MUST require representative profiling, parser-bottleneck proof, and preservation
  of canonical helper boundaries before the dependency becomes part of the active parser path

#### Scenario: projections require repeated query evidence

- GIVEN a large JSONL stream is not known to have a bounded reader or projection
- WHEN skill opportunity scan evaluates storage posture
- THEN the stream MUST be reported as an existing skill-portfolio opportunity
- AND the recommended action MUST be a bounded reader, compaction, or projection based on repeated
  random-access, join, or long-window analytics evidence
