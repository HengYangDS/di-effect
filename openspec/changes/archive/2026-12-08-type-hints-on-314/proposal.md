# Proposal

## Why

An independent review of Change `python-range-314` found that it made `get_type_hints_cached` read
annotations with `annotationlib.get_annotations` in its `VALUE` format, falling back to its `STRING`
format, in place of `typing.get_type_hints`. The two are not equivalent: `get_annotations` leaves a
string annotation as a string and a string inside a subscript as an unresolved forward reference,
and it reads a class's own annotations without those of its bases. On the landed tree a
constructor whose hints are quoted, or written in a module with `from __future__ import
annotations`, is no longer injected; the documented cycle-breaking form `Lazy[Inject["B"]]` fails to
register; and a configuration class ignores the annotated fields of its bases.

Separately, on Python 3.14 `inspect.signature` evaluates annotations by default, and so does
reading `__annotations__`. A parameter annotated with a name imported only for type checking
therefore makes registration raise `NameError`, as it already did in 0.5.0 on 3.14, though the
container reads only the parameters' names and kinds. The same review noted that the module that
defines `HttpStatusError.close` does not say that its callers must call it.

## What Changes

- `get_type_hints_cached` reads hints with `typing.get_type_hints` again and caches only a read in
  which every name resolves. When a name cannot be resolved, each hint that contains an
  unresolvable name, alone or inside a marker, is one forward reference for the whole annotation,
  which the parser reads as unmarked; every other hint keeps its value.
- The six `inspect.signature` calls that read only parameter names and kinds ask for the
  `FORWARDREF` annotation format, so an unresolvable annotation does not stop them.
- Tests cover a quoted constructor hint, a constructor in a module that postpones annotations, a
  lazy string forward reference that breaks a cycle, configuration classes with inherited fields
  and with a field typed only for type checking, a name defined after a first read, registration
  with names imported only for type checking alone and inside a marker, and each signature read.
- The Ruff configuration's reason for ignoring `TC001` to `TC003` names the current reader, and the
  HTTP adapter's usage note names `HttpStatusError.close`.
- The changelog records the fix for names imported only for type checking.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `core-runtime`: a requirement that the container reads annotations as Python evaluates them.

## Impact

- `di-effect-core`: `typing/type_hints.py`, `computation/marker_contracts.py`, `runtime/cache.py`
  and `runtime/sdk/boundary.py`. `di-effect-data`: `pipeline/plan/runner.py`.
  `di-effect-adapters`: `database/dolphindb/sessions/factory.py`, and the docstring of
  `network/http.py`. `.config/checks/ruff/ruff.toml`: one comment. `CHANGELOG.md`: one entry.
- String annotations and inherited fields behave as they did before Change `python-range-314`. On
  Python 3.14 a name imported only for type checking leaves its parameter unmarked instead of
  making registration raise `NameError`. No public API changes.
- Out of scope: other uses of `annotationlib` or of the `FORWARDREF` format.
