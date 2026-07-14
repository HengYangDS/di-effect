# Design: py312-typing-backport-retirement

---

## Boundary

The active Python floor is 3.12, so `typing.Protocol`, `typing.TypedDict`,
`typing.runtime_checkable`, `typing.ParamSpec`, and `typing.Literal` are the canonical runtime
surfaces for this repository when those names are needed. Package metadata and generated
requirements should not carry `typing-extensions` solely for those stdlib-available names.

The portability import proof remains the enforcement surface. It should continue to allow
`typing_extensions` only when a future typing surface is explicitly admitted by the Python
portability authority and is not available from the active runtime floor.

---

## Non-Goals

- Do not rewrite archived OpenSpec history.
- Do not add a new Python runtime authority.
- Do not change the Python 3.12 floor or the Python 3.12/3.13/3.14 proof lane set.
- Do not add compatibility dependencies to preserve removed runtime floor behavior.
