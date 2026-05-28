# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels across live records.

#### Scenario: semantic reference label policy is machine-owned

- GIVEN the repository validates semantic Markdown reference labels
- WHEN `di-effect docs check content reference-labels` evaluates live governed Markdown
- THEN the checker MUST load disallowed generic labels from the tracked native Markdown policy
- AND diagnostics SHOULD derive suggested semantic role labels from that same policy
- AND cache fingerprints MUST include the policy file so policy-only changes rerun the check
- AND the checker MUST NOT introduce a separate reference-label policy file or second rules engine
