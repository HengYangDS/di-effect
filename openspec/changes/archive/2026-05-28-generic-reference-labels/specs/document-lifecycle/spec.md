# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels across live records.

#### Scenario: governed docs render non-tracked local and runtime paths as literals

- GIVEN a governed document mentions a local-only `.ai/...` path or a runtime artifact path under
  `var/`
- AND the repository does not track a live target at that location
- WHEN maintainers normalize the document
- THEN the path MUST be rendered as a literal code reference instead of a Markdown link
- AND tracked repository targets MAY remain Markdown links

#### Scenario: semantic link labels identify reference roles

- GIVEN a tracked Markdown document uses a reference-style or inline Markdown link to point at a
  code module, proof, decision, registry, schema, runbook, evidence artifact, or supporting document
- WHEN documentation content checks scan that document
- THEN the visible link label MUST identify the target role or concrete target identity
- AND generic labels such as `source` or `reference` MUST NOT be accepted as the visible link label
- AND documentation normalizers MUST NOT generate new `source` link labels when rewriting long links

#### Scenario: semantic reference label checks skip archived records

- GIVEN a tracked Markdown document lives under an `archive` path segment
- WHEN documentation content checks scan semantic reference labels
- THEN the checker MUST skip that archived document
- AND historical `source` link labels in archived records MUST NOT require rewrite
- AND live documentation surfaces outside archive paths MUST remain governed by semantic link-label
  validation

#### Scenario: default semantic reference label scan covers live governed Markdown

- GIVEN a live governed Markdown document exists under docs, rules, skills, OpenSpec specs, an
  active OpenSpec change, or a root agent entrypoint
- AND that live document uses a generic visible link label such as `source` or `reference`
- WHEN `di-effect docs check content reference-labels` runs without explicit path arguments
- THEN the checker MUST report the generic link label
- AND the default scan MUST use the existing repo Markdown path scanner and fingerprint cache rather
  than adding a second OpenSpec-specific checker
