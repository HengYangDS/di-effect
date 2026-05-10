# Delta for output-governance

---

## MODIFIED Requirements

### Requirement: Retained Pytest Reports Match Terminal-Visible Counts

Retained pytest public reports MUST derive outcome and collection counts from terminal reporter
statistics when those statistics are available, while preserving the existing in-memory fallback for
direct unit invocation.

#### Scenario: retained report uses terminal reporter stats

- GIVEN pytest has a terminal reporter with final outcome and collection statistics
- WHEN the retained public report is finalized
- THEN the report MUST use those terminal-visible counts as the public count source
- AND persisted evidence MUST match the counts shown to the operator

#### Scenario: retained report keeps fallback counts

- GIVEN the retained report finalizer runs without terminal reporter statistics
- WHEN it computes public counts
- THEN it MUST fall back to the prior in-memory count source
- AND the report MUST still include the expected public outcome and collection fields

### Requirement: Generated Opportunity Reports Use Canonical Artifact Projections

Opportunity JSON and Markdown reports MUST use the canonical artifact projection lifecycle for both
check and write modes so the two modes share rendering, comparison, and output-path semantics.

#### Scenario: check and write share one projection

- GIVEN an opportunity command can emit JSON or Markdown evidence
- WHEN the command runs in check mode and write mode for the same inputs
- THEN both modes MUST construct the report through the same canonical artifact projection
- AND check-mode drift MUST describe the same file content that write mode would materialize
