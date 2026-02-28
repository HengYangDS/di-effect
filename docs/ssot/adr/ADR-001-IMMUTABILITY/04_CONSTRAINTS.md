# ADR-001 Constraints

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**: [../ADR-001-IMMUTABILITY.md](../ADR-001-IMMUTABILITY.md)

- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see
  [tox.ini](../../../../tox.ini)).

- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009); runtime gaps use
  ADR-008.

- **Project Standard**: Simple value objects use `di_effect_compat.attrs.frozen` (wrapper with
  capability-driven slots guard for Generic + slots); **no dataclasses** (see
  [context_rationale.md](../../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate)).

- **Dependency Policy**: Immutability uses `di_effect_compat.attrs.frozen` + tuples for value
  objects; `pyrsistent` is used where structural sharing matters (graph). MapBackend selection is
  defined in ADR-029.

- **Dependency reuse**: Prefer mature packages in `pyproject.toml`; avoid bespoke frameworks.

- **Dependency Versions**: Minimums are attrs >= 22.2.0, pyrsistent >= 0.18; MapBackend backend
  versions (immutables) are defined in ADR-029; pins/ranges and env markers are SSOT in
  [pyproject.toml](../../../../pyproject.toml); Python 3.6 uses pinned versions, Python 3.7+ uses
  compatible ranges.

- **SSOT**: Dependencies/compatibility/versions/CI are only referenced here, not duplicated.
