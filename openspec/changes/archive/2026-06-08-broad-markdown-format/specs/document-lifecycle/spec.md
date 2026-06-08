## MODIFIED Requirements

### Requirement: Markdown Format Gates Use Canonical Formatter Semantics

Repository Markdown format gates MUST evaluate tracked Markdown files using the repository-owned
formatter wrapper and MUST require hosted docs mdformat failures on live OpenSpec spec files to be
closed by `di-effect docs format markdown`.

#### Scenario: broad policy README drift is repaired through the repository formatter

- GIVEN broad local policy reports Markdown format drift in governed README or examples
  documentation
- WHEN the drift is repaired
- THEN maintainers MUST run `di-effect docs format markdown` on the reported files
- AND the repair MUST NOT use raw `mdformat` or hand-edited wrapping to bypass repository formatter
  semantics
