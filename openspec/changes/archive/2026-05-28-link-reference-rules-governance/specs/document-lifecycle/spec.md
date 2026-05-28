## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed docs MUST avoid dead Markdown links for non-tracked local or runtime
paths.

#### Scenario: semantic link labels identify reference roles

- GIVEN a tracked Markdown document uses a reference-style or inline Markdown link to point at a
  code module, proof, decision, registry, schema, runbook, evidence artifact, or supporting document
- WHEN documentation content checks scan that document
- THEN the visible link label MUST identify the target role or concrete target identity
- AND the generic label `source` MUST NOT be accepted as the visible link label
- AND documentation normalizers MUST NOT generate new `source` link labels when rewriting long links
