# ADR-029 Constraints

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**: [../ADR-029-MAPBACKEND_STRATEGY.md](../ADR-029-MAPBACKEND_STRATEGY.md)

- **Compatibility**: Python 3.6+; CI matrix SSOT in `tox.ini` `envlist` (see
  [tox.ini](../../../../tox.ini)).

- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009); runtime gaps use
  ADR-008.

- **Dependency Policy**: `pyrsistent` is core; `immutables` is optional (extras `immutables`).

- **Compat boundary**: MapBackend selection lives in `di_effect_compat.map_backend`; core depends on
  compat directly (ADR-032).

- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses
  (see
  [context_rationale.md](../../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate)).

- **Dependency reuse**: Prefer mature packages in `pyproject.toml`; avoid bespoke frameworks.

- **Dependency Versions**: Version ranges and extras SSOT in
  [pyproject.toml](../../../../pyproject.toml).

**Continued**:

- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.
