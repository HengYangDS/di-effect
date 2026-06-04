## ADDED Requirements

### Requirement: Markdown Format Preflight Matches Runtime Scope

Markdown format proof lanes MUST compute cache-hit fingerprints from the same Markdown file set that
the underlying formatter command will scan, including implicit governed defaults and scoped target
files.

#### Scenario: include-ssot default scans live OpenSpec specs

- GIVEN `di-effect docs format markdown --check --include-ssot` runs without explicit path arguments
- WHEN the formatter resolves its default Markdown inputs
- THEN it MUST include tracked Markdown under `docs/`
- AND it MUST include live OpenSpec spec Markdown under `openspec/specs/`
- AND it MUST NOT include archived OpenSpec changes by default

#### Scenario: policy preflight expands scoped target files

- GIVEN a policy markdown-format step passes `--targets-file <path>`
- AND the target file contains newline-delimited Markdown paths
- WHEN the policy preflight decides whether the markdown-format cache is a hit
- THEN it MUST fingerprint the expanded target paths
- AND it MUST NOT fingerprint the target-file path as if it were the formatter input
