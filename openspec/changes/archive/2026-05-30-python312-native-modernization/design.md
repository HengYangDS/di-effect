# Design: Python 3.12 Native Modernization

---

## Decision

The repository should treat Python 3.12-native syntax as the default active code shape. Ruff's
pyupgrade family becomes part of the normal lint lane instead of a strict-only advisory surface.

The first destructive batch keeps behavior stable and focuses on forms that tooling can prove:

- built-in collection generics over `typing.List` / `typing.Dict` / `typing.Tuple` / `typing.Set`;
- `T | None` and `A | B` over `Optional[T]` and annotation-only `Union[A, B]`;
- variable annotations over `# type:` comments;
- f-strings over `.format(...)` where Ruff can rewrite safely;
- `type` aliases for simple Python 3.12 alias declarations where runtime behavior stays explicit.

## Boundaries

`typing.Union` can remain only where it is a runtime special-form value, such as union-origin
introspection in casting code. Test fixture strings that intentionally model retired syntax remain
unchanged because they are scanner inputs, not active code style.

`from __future__ import annotations` is allowed here as a local source-shape enabler for forward
references and PEP 604 annotations. It is not a compatibility shell and does not create a second
runtime authority.

## Follow-Up Lines

This batch deliberately does not mix in Typer-to-Cyclopts or attrs-to-dataclass/Pydantic migration.
Those are API/model ownership transitions, not purely mechanical syntax modernization. They should
follow after the Python-native gate is active so future API/model migrations cannot carry old syntax
forward.
