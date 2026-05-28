# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels across live records.

#### Scenario: semantic link labels identify reference roles

- GIVEN a tracked Markdown document uses a reference-style or inline Markdown link to point at a
  code module, proof, decision, registry, schema, runbook, evidence artifact, workflow surface,
  external target, resource, or supporting document
- WHEN documentation content checks scan that document
- THEN the visible link label MUST identify the target role or concrete target identity
- AND generic labels such as `source` or `reference` MUST NOT be accepted as the visible link label
- AND documentation normalizers MUST NOT generate new `source` or `reference` link labels when
  rewriting long links
- AND when no semantic role applies, documentation normalizers MUST use concrete target identity
  rather than a generic fallback label
