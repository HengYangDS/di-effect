# Proposal: Bind Repository Checks To The Tools They Name

## Why

`repository-checks` states three requirements and five scenarios, and no scenario named a test. What
carries them lives in three places that nothing compared: the repository's Ruff configuration, the
proof gates in `.ethos/profile.toml`, and the Nox sessions in `noxfile.py`. A rule the proof enforces
could be silenced in the repository's own lint without any test noticing, a task the pipelines cannot
start could reach them with a proof that does not render it, and the DuckLake session could stop
creating the catalog its acceptance needs while its gate still passed.

Reading the Ruff configuration against the static gate found the first of these true today: the
per-file ignores of `tests/**`, `examples/**` and `__init__.py` silenced fourteen rules the gate
enforces with the same tool — `B011`, `B017`, `B018`, `B023`, `B904`, `E402`, `E701`, `E731`, `E741`,
`F401`, `F403`, `F405`, `F811` and `F841`. None of them fires on the tree, so the ignores were silent
as well as wrong.

## What Changes

- The fourteen silencing entries leave `.config/checks/ruff/ruff.toml`; the repository's lint passes
  without them.
- `ruff==0.17.6` joins the `test` dependency group, so the unit suite runs the repository's own Ruff
  as `python -m ruff` at the version the `check` group already pins.
- `tests/unit/repository/test_repository_checks.py` gains one test per scenario, plus one for the
  requirement's first sentence. Three run the real tool: Ruff over a 101-character line read as if it
  were a test module, and `mise` over a task whose script cannot render.
- The write-conflict scenario names the integration test that refuses a concurrent update of the same
  rows, which is the obligation the acceptance exists to prove.
- `tests/unit/repository/test_spec_acceptance.py` adds `repository-checks` to `BOUND`.

Out of scope: changing a proof gate, a session, or any Ruff rule the gate does not enforce; running
the DuckLake acceptance in the unit suite.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-checks`: the five scenarios gain acceptance lines; their text does not change.

## Impact

- Configuration: fourteen per-file ignores removed from the Ruff configuration.
- Dependencies: one locked tool added to the `test` group; `uv.lock` gains two lines.
- Tests: one new module in `tests/unit/repository/`, and one line in `test_spec_acceptance.py`.
- No product code changes and no behaviour changes.
