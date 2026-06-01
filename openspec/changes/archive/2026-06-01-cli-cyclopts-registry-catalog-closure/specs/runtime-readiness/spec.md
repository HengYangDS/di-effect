# Delta for Runtime Readiness

---

## ADDED Requirements

### Requirement: Command-Plane Catalog Changes Frontload Focused Contract Tests

Runtime readiness MUST route CLI framework pilot policy and command-plane registry payload changes
to focused local changed-scope tests that prove command-kind catalog expectations before hosted
portability lanes become the first detector.

#### Scenario: CLI framework pilot policy edits select command-plane closure tests

- GIVEN `.config/tooling/repo/cli_framework.toml` changes the bounded Cyclopts pilot command set
- WHEN changed-scope test selection computes focused tests for the edit
- THEN it MUST include the CLI framework policy loader tests
- AND it MUST include the CLI framework policy interface tests
- AND it MUST include command-plane registry catalog contract tests
- AND it MUST include command-plane Cyclopts pilot registration tests

#### Scenario: command-plane registry payload edits select registry closure tests

- GIVEN a command-plane registry manifest or extension payload changes under the CLI package-owned
  registry data
- WHEN changed-scope test selection computes focused tests for the edit
- THEN it MUST include command-plane registry catalog contract tests
- AND it MUST include command-plane Cyclopts pilot registration tests
- AND hosted portability suites MUST NOT be the first proof lane to discover stale command-kind
  expectations for that payload change
