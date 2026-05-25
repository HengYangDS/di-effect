## ADDED Requirements

### Requirement: Documentation Link Probes Emit Distinct Summaries

Documentation proof lanes that run lychee link probes MUST emit probe-specific summaries instead of
leaving operators to distinguish repeated raw lychee compact output.

#### Scenario: fast docs checks distinguish lychee probe summaries

- GIVEN `di-effect docs check fast` runs both lychee link probes
- WHEN the external-link probe completes
- THEN the output MUST include a summary that names the external-link probe
- AND the external-link probe MUST limit checked schemes to `http`, `https`, and `mailto`
- WHEN the local-anchor probe completes
- THEN the output MUST include a summary that names the local-anchor probe
- AND the local-anchor probe MUST limit checked schemes to `file` links and include fragments
- AND the lane MUST preserve lychee diagnostic details when a probe fails
- AND it MUST NOT emit repeated unlabeled lychee compact summaries as the primary success signal
