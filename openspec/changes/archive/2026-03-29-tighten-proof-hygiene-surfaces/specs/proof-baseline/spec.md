# Proof Baseline Specification Delta

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Proof Lanes Retire Recurring Hygiene Residue

Tracked files touched by proof-baseline hooks MUST be stored in their canonical encoding,
formatting, docstring, and markdown-spacing state so repeated proof runs do not create avoidable
workspace drift.

#### Scenario: markdown formatting compacts redundant blank lines after protected blocks restore

- GIVEN a governed Markdown file is formatted through the repository markdown pipeline
- AND the file contains frontmatter, fenced code blocks, math blocks, or adjacent list items
- WHEN formatting completes
- THEN redundant blank lines outside those protected regions MUST collapse to the canonical stored
  form
- AND subsequent proof runs MUST not keep rewriting the same spacing drift

#### Scenario: generated quality inventory stays policy-compliant through private helper wrappers

- GIVEN the quality tooling inventory generator reuses helper logic across `scripts/`
- WHEN proof-baseline governance evaluates script layout and generated inventory coverage
- THEN helper wrappers used only for script-surface composition MUST remain private to the script
  context
- AND the generated inventory projection MUST still preserve correct proof-step and tool coverage
  counts
