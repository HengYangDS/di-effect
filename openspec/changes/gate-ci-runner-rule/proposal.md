# Proposal: State That a Proof Gate Must Be Satisfiable on Both CI Runners

## Why

The `services-acceptance` gate added on 2027-01-01 failed on the macOS GitHub runner, which
has no Docker daemon, while it passed on the Ubuntu runner. The CI workflow runs the full
proof on both `ubuntu-24.04-arm` and `macos-latest`, and ETHOS 0.3.0-beta.3 gives a gate no
host condition (DR-0111). CONTRIBUTING states that the CI workflow is generated and where
to change it, but not that a gate declared in `.ethos/profile.toml` runs on both runners. The
owner asked on 2027-01-02 to write that rule into CONTRIBUTING.

## What Changes

- Add one paragraph to the "Check a change" section of `CONTRIBUTING.md`: the CI workflow runs
  the full proof on both `ubuntu-24.04-arm` and `macos-latest`, so a proof gate in
  `.ethos/profile.toml` must be satisfiable on both; a gate needing a host service such as a
  running Docker daemon fails on a runner without it (DR-0111).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None: the change states an existing rule in the contributor guide; no requirement changes.

## Impact

- `CONTRIBUTING.md`.
- `openspec/changes/gate-ci-runner-rule/` (this change).
