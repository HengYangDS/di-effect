# Design: strict-profile-root-annotations

## Decision

Close the pre-push strict Ruff residual directly in the two active root surfaces that emitted it.
The pytest fixture is a generator fixture, so `Iterator[None]` is the precise public return shape.
The monkeypatch wrapper intentionally forwards unknown metadata-validation arguments, so `object`
marks the dynamic call boundary while a minimal protocol preserves the returned issue shape used by
the filter.

For `repo_path_bootstrap.py`, the host-env status return type is useful to analyzers but unsafe as a
startup import. The design therefore uses `TYPE_CHECKING` and a quoted `HostEnvStatus | None`
annotation, keeping runtime import behavior unchanged.

## Alternatives Rejected

- Adding strict-audit exceptions would weaken the protected publication gate.
- Importing host-env status at runtime from root bootstrap would thicken startup and risk recursive
  bootstrap behavior.
- Widening the return type to `object | None` would satisfy Ruff but lose the analyzer-visible owner
  contract.
