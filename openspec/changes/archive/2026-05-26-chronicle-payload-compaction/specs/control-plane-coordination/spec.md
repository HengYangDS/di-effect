# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Coordination Carriers Stay Context-Bounded

Control-plane coordination carriers MUST bound high-cardinality projections while preserving enough
metadata for operators to see when data was truncated. Agent-facing coordination projections MUST
also separate active work, retained evidence, and disposable runtime residue.

#### Scenario: transition Chronicle payload reference carriers are bounded

- GIVEN a transition Chronicle projection receives more payload reference values than the configured
  preview limit
- WHEN the projection writes transition `payload` fields such as `files`, `paths`,
  `inscription_refs`, `changed_files`, or `final_changed_files`
- THEN the nested payload field MUST store only a bounded preview
- AND the nested payload MUST store the full field count
- AND the nested payload MUST mark the field as truncated

#### Scenario: legacy Chronicle payload references compact during loading

- GIVEN an existing Chronicle file contains legacy transition rows with unbounded payload reference
  fields such as `files`, `paths`, `inscription_refs`, `changed_files`, or `final_changed_files`
- WHEN a control-plane read surface loads Chronicle rows
- THEN the returned nested payload field MUST contain a bounded preview
- AND it MUST preserve full count and truncation metadata
- AND loading MUST NOT physically rewrite the Chronicle file

#### Scenario: physical compaction rewrites nested Chronicle payload references

- GIVEN the shared Chronicle file contains rows with unbounded transition payload reference fields
- WHEN an operator runs `di-effect control-plane compact`
- THEN the compacted Chronicle file MUST store bounded previews for those nested payload fields
- AND the archived original MUST retain the pre-compaction rows
