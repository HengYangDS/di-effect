# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Format Selection Gates Block Retired Format Surfaces

Format selection MUST fail repository-owned files that use retired or noncanonical formats, even
when the same extension remains valid for other tool-bound paths.

#### Scenario: exact retired format path fails

- GIVEN format-selection policy declares an exact disallowed file path with migration guidance
- AND that file exists in the selected full or changed scope
- WHEN `di-effect repo check quality format-selection` evaluates the scope
- THEN the gate MUST fail
- AND the report MUST include the rejected path and migration guidance
