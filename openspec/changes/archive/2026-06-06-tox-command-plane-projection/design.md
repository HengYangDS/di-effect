# Design: tox-command-plane-projection

## Reuse Decision

Reuse the existing command-plane registry builder:

- `build_required_command_plane_tool_command('test.tox-matrix')`

This keeps the autonomy rollout projection aligned with the published `di-effect test tox-matrix`
surface and avoids hand-maintained command tokens.

## Implementation

- Change `build_runtime_tox_command()` to return the registered command-plane command.
- Add a unit test proving the builder returns `['di-effect', 'test', 'tox-matrix']`.
- Add an OpenSpec scenario that treats bare tox in rollout automation as a retired second
  entrypoint.

## Risk

The behavioral impact is limited to command-row projection. `tox.ini` remains the matrix
configuration projection consumed by the tox-matrix runtime.
