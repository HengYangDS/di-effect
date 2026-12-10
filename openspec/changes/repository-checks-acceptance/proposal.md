# Proposal: Bind Repository Checks To The Tools They Name

## Why

`repository-checks` states three requirements and five scenarios, and no scenario names a test. What
carries them lives in three places that nothing compares: the repository's Ruff configuration, the
proof gates in `.ethos/profile.toml`, and the Nox sessions in `noxfile.py`. A rule the proof enforces
can be silenced in the repository's own lint without any test noticing; a task the pipelines cannot
start can reach them with a proof that does not render it; the DuckLake acceptance can stop running
its conflict obligation and its gate would still report a pass.

## What Changes

- `tests/unit/repository/test_repository_checks.py` gains one test per scenario. Two of them run the
  real tool on a fixture rather than reading a declaration, because a declaration that disagrees with
  the tool is exactly the failure the scenarios are about: `ruff` over a file with an overlong line
  inside a string, and `mise` over a task that cannot render.
- The acceptance line of the write-conflict scenario names the integration test that refuses a
  concurrent update of the same rows, which is the obligation the acceptance exists to prove.
- `tests/unit/repository/test_spec_acceptance.py` adds `repository-checks` to `BOUND`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-checks`: the five scenarios gain acceptance lines; their text does not change.

## Impact

- Tests: one new module in `tests/unit/repository/`, and one line in `test_spec_acceptance.py`.
- No product code changes, no configuration changes, no behaviour changes.
- The new tests shell out to `ruff` and `mise`, which the toolchain installs for both CI pipelines.
