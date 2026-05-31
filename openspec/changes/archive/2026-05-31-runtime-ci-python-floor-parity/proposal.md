# Proposal: runtime-ci-python-floor-parity

## Why

The repository already declares Python 3.12 as the runtime floor and uses Python 3.13/3.14 only as
portability lanes, but some active guidance still names `tox.ini` as the CI matrix SSOT or carries
old `Python 3.7+` Ruff notes. That makes the actual authority ambiguous for agents and leaves drift
to human review or CI interpretation.

The existing CI runtime policy checker already validates CI YAML, package metadata, optional
dependency posture, and CLI-framework gates from their owners. It should also stop active runtime
guidance from reintroducing stale authority claims.

## What Changes

- Normalize active ADR, runbook, planning, and guideline wording so Python runtime/portability
  authority is `.config/tooling/repo/python_portability_authority.toml`.
- Keep `tox.ini` and hosted/local CI matrices as projections rather than Python-version authority.
- Extend the existing CI runtime policy checker to scan active runtime guidance for stale SSOT and
  retired Ruff runtime-floor claims.
- Add focused tests proving the checker catches old `tox.ini` SSOT wording, missing accepted-ADR
  authority references, and `Requires Python 3.7+` guidance.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=python-runtime-authority-projection; reuse=extend; change=active
  runtime guidance becomes part of the CI runtime policy proof boundary.

## Non-Goals

- Rewriting historical archives or release notes.
- Changing the Python runtime floor, portability lanes, package metadata, or hosted CI matrix.
- Introducing a new Python-version authority file or replacing the existing CI runtime checker.
