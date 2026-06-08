## ADDED Requirements

### Requirement: Remote Changed-Scope Docs Format Covers Live And Archived OpenSpec Markdown

Remote changed-scope docs proof MUST enforce the repository markdown formatter across live OpenSpec
specs and archived OpenSpec change documents that appear in the pushed branch delta.

#### Scenario: pushed branch delta includes archived OpenSpec markdown

- GIVEN a pushed branch delta includes live OpenSpec specs or archived OpenSpec change documents
- WHEN remote docs checks run markdown format validation
- THEN each changed OpenSpec markdown file MUST match `di-effect docs format markdown` output
- AND formatter drift MUST fail with the concrete path before the pipeline can pass.
