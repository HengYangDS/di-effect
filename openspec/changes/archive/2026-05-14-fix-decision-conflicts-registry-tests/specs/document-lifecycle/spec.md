# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Decision Conflict Tests Seed Decision Family Registry

Decision conflict validation tests that construct temporary repository records MUST seed the
decision-family registry before invoking registry-backed discovery.

#### Scenario: conflict fixtures preserve registry-backed coverage

- GIVEN a focused decision conflict test constructs ADR or DEC records in a temporary repository
- WHEN the test invokes decision conflict discovery
- THEN the temporary repository MUST contain the decision-family registry required by production
  discovery
- AND the test MUST continue to report expected status ledger conflicts and duplicate primary ids
  without relying on implicit directory discovery
