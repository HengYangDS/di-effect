## MODIFIED Requirements

### Requirement: Command-Plane Catalog Changes Frontload Focused Contract Tests

Runtime readiness MUST route CLI framework pilot policy and command-plane registry payload changes
to focused local changed-scope tests that prove command-kind catalog expectations before hosted
portability lanes become the first detector.

#### Scenario: CLI framework pilot policy edits update policy-loader snapshots

- GIVEN `.config/tooling/repo/cli_framework.toml` changes the bounded Cyclopts pilot command set
- WHEN changed-scope tests validate the edit before publication
- THEN the validation scope MUST include the CLI framework policy-loader default snapshot
- AND it MUST include the CLI framework interface snapshot
- AND both snapshots MUST contain the same migrated pilot command tuple
- AND local pre-push changed tests MUST reject stale policy-loader expectations before remote
  publication
