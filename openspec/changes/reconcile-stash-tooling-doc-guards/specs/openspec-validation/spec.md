# Delta for openspec-validation

## MODIFIED Requirements

### Requirement: Repository Validation Covers Documentation Import Entry Points

Repository validation MUST detect broken or incomplete documentation import and
reference entrypoints when recovery work changes example indexes, runbook guidance, or
doc-check planning surfaces.

#### Scenario: Changed documentation entrypoints are validated

- GIVEN a change touches `examples/`, `docs/guides/reference/`, or repository doc-check
  planning scripts
- WHEN repository validation runs on the staged recovery set
- THEN the validation surface MUST include documentation import or entrypoint checks
- AND inconsistent or missing documentation import surfaces MUST fail before merge

### Requirement: Residual Stash Recovery Must Not Regress Newer Package Owners

Residual stash reconciliation MUST preserve newer landed package implementations when an
older stash snapshot conflicts with the current repository owner.

#### Scenario: Older stash conflicts with newer landed package code

- GIVEN a recovered stash modifies a `packages/` implementation that has already been
  superseded on `dev`
- WHEN maintainers reconcile the stash against current `HEAD`
- THEN they MUST preserve the newer landed package owner
- AND they MUST recover only the non-regressing residual docs, config, scripts, and
  tests from the stash snapshot
