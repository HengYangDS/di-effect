## ADDED Requirements

### Requirement: DocOS Uniqueness Applies Tracked Policy

DocOS uniqueness checks MUST consume the tracked uniqueness policy for defaults, filters,
normalization, and near-duplicate thresholds.

#### Scenario: policy filters exclude governed template families

- GIVEN the DocOS uniqueness policy declares skipped filenames or skipped path substrings
- WHEN the uniqueness runtime scans selected Markdown paths
- THEN skipped paths MUST NOT contribute to exact or near-duplicate findings
- AND intentionally templated documentation families MAY remain governed by their template review
  surface instead of the generic uniqueness check

#### Scenario: normalized near duplicates are reported

- GIVEN the DocOS uniqueness policy declares normalization patterns, a similarity threshold, and a
  minimum length-ratio threshold
- WHEN selected Markdown files normalize to the same or sufficiently similar text
- THEN the uniqueness runtime MUST report exact duplicates or near duplicates up to `max_pairs`
- AND comparisons below the minimum length ratio MUST NOT produce near-duplicate findings
