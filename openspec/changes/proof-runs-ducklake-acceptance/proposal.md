# Proposal

## Why

The DuckLake write-conflict acceptance states that a single interpreter cannot falsify it: two
connections in one process are one scheduler's view. No proof runs it. The modules that carry the
obligation run only when a catalog and a data directory are named in the environment, so a change
that breaks the obligation passes every gate and reaches a pipeline.

## What Changes

- The proof gains a gate that runs the DuckLake acceptance, the two-process write conflict
  included, against a catalog the check creates for itself.
- The capability states that the proof runs the acceptance a catalog switch turns on.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-checks`: a requirement that the proof runs the DuckLake acceptance.

## Impact

- Root `pyproject.toml`: one dependency group. `noxfile.py`: one session.
- `.ethos/profile.toml`: one gate, named in the proof's own gate list.
- The proof gains one step that runs the acceptance in an environment holding the DuckDB and
  PyArrow extras.
- Out of scope: a Postgres catalog, which the acceptance does not exercise, and the service
  tests, which own the Compose stacks.
