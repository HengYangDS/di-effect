## MODIFIED Requirements

### Requirement: Format Selection Inventory Is Host-Stable

The generated format-selection JSON allowlist inventory MUST be derived from the tracked policy and
Git-tracked repository files, not from host-local runtime materialization.

#### Scenario: generated docs metadata JSON appears in the format-selection inventory

- GIVEN a generated docs metadata JSON artifact is tracked under `docs/_meta`
- AND the artifact is approved as an exact JSON allowlist entry in
  `.config/tooling/repo/format_selection.toml`
- WHEN `di-effect docs sync format-selection-guide` renders the JSON allowlist table
- THEN the generator metadata MUST classify that exact file without broadening the `docs/_meta` JSON
  allowlist
- AND the generated guide table MUST include the file with a semantic generated-artifact rationale
