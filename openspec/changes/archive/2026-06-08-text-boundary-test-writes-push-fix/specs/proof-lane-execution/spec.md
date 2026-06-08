# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Structured Test Fixture Writes Use Canonical Boundary Helpers

Proof-lane tests that write JSON or TOML fixture files MUST use the canonical test helper for that
format instead of direct `Path.write_text(...)` serialization.

#### Scenario: JSON and TOML test fixtures avoid direct text-boundary writes

- GIVEN a test needs to materialize a JSON or TOML fixture file
- WHEN the fixture content is written to disk
- THEN JSON fixtures MUST use `tests._json` writer helpers
- AND TOML fixtures MUST use `tests._toml` writer helpers or canonical stdlib TOML writers
- AND direct `Path.write_text(...)` writes MUST NOT be used for JSON or TOML fixture serialization
