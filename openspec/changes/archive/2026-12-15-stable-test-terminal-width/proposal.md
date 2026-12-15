# Proposal: Render CLI Output at One Width in Tests

## Why

The CLI prints its reports through Rich's global console. Without a terminal, Rich lays out at the
width in `COLUMNS` or, when that is unset, at 80 columns, and it breaks a long path across lines. A
test that matches a path in rendered output then passes or fails with the length of its temporary
directory: a full proof, whose temporary root is long, blocked on such a test after it had passed
locally. `tests/_cli_output.py` already names a stable width of 240 columns and a helper that
applies it, but nothing calls them, so every test renders at whatever width its environment gives.

## What Changes

- The pytest settings set `COLUMNS=240` for every test session and require pytest-env, which
  applies it, so Rich renders at one width whatever the terminal, the runner or the temporary path.
- `tests/_cli_output.py` drops the helpers that nothing calls: the runner protocol, the
  stable-terminal invoker, its width constant and the soft-wrap helper.
- A new test pins the width a test session gives Rich.
- `tests/README.md` states the width.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Tests and their settings only; no product code, dependency or generated projection changes.
- Rendered output in tests wraps at 240 columns instead of 80; no test depends on 80.
