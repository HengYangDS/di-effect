# ADR-023 Constraints

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**: [../ADR-023-RESULT_TYPE_DEFINITION.md](../ADR-023-RESULT_TYPE_DEFINITION.md)

- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see
  [tox.ini](../../../../tox.ini)).

- **Backports**: typing_extensions is allowed and preferred for advanced typing.

- **Project Standard**: Use di_effect_compat.attrs.frozen with slots; no dataclasses; follow
  [context_rationale.md](../../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate).

- **Error Type**: E is bound to Exception (not BaseException); Safe API catches Exception or an
  explicit subset only.

- **TypeVar Policy**: Must follow ADR-009 TypeVar Registry and naming conventions.

- **Safe Encoder**: Safe encoding contract and adapters are SSOT in ADR-026; Result logging uses
  `di_effect_core.serde.safe_encode`.

- **Result Representation**: Result is a closed hierarchy; typing.Union may be used locally for
  narrowing but is not the definition.

**Continued**:

- **Dependency reuse**: Prefer mature packages in `pyproject.toml`; avoid bespoke frameworks.
- **Dependency Versions**: Version ranges are SSOT in [pyproject.toml](../../../../pyproject.toml)
  and lock files.
- **SSOT**: Compatibility and dependency policy are defined in `tox.ini` and `pyproject.toml`; this
  ADR only references them.
