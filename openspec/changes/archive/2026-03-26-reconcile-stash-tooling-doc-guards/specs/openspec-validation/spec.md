# Delta for openspec-validation

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Repository Validation Covers Documentation Import Entry Points

Repository validation MUST detect stale or incomplete documentation import entrypoints
when maintainers change live docs, examples, or doc-check planning surfaces.

#### Scenario: Changed documentation entrypoints are validated

- GIVEN a change touches documentation import examples or doc-check planning surfaces
- WHEN repository validation runs on the reconciled recovery set
- THEN the validation surface MUST include documentation import checks
- AND known historical or intentionally invalid examples MUST be allowed only in
  explicitly marked negative-example context

### Requirement: Tracked Documentation Navigation Must Stay Repo-Neutral

Tracked documentation and generated navigation inventories MUST expose concrete
repository paths as repo-relative Markdown links and MUST reject host-specific absolute
filesystem guidance.

#### Scenario: Runbook and navigation entrypoints are regenerated or edited on one host

- GIVEN maintainers update tracked navigation docs or regenerate the CLI inventory block
- WHEN repository validation runs on the reconciled recovery set
- THEN concrete repository sources MUST render as repo-relative Markdown links
- AND Windows or POSIX home-directory absolute paths MUST fail validation before merge

### Requirement: Tool Stack Posture Inventory Declares Launcher Contracts

Repository tooling inventories MUST treat tool stacks as typed launcher surfaces rather
than only compose/readme metadata.

#### Scenario: Tool stack posture is validated and reported

- GIVEN maintainers add or reconcile a tool stack registry entry
- WHEN repository validation or quality-tool inventory generation runs
- THEN every stack MUST declare one canonical launcher kind
- AND launcher profiles MUST satisfy the launcher-specific contract for that kind
- AND generated inventory artifacts MUST report launcher coverage and delegated
  launcher profiles

### Requirement: Changed-Only Validation Reuses Shared Diff-Base Resolution

Changed-only repository validation MUST resolve diff bases through the shared
upstream-aware diff-base helper when no explicit base ref is provided.

#### Scenario: Changed-only Python validation runs without an explicit base

- GIVEN maintainers run changed-only validation for Python 3.6 compatibility
- WHEN no explicit `--base` ref is passed
- THEN the checker MUST resolve the base through the shared diff-base helper
- AND the resolved base MUST be used for changed-file selection before scanning
