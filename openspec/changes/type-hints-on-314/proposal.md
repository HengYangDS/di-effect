# Proposal

## Why

Change `python-range-314` made `get_type_hints_cached` read annotations with
`annotationlib.get_annotations` in its `VALUE` format, falling back to its `STRING` format, in
place of `typing.get_type_hints`. The two are not equivalent: `get_annotations` leaves a string
annotation as a string and a string inside a subscript as an unresolved forward reference, and it
reads a class's own annotations without those of its bases. On the landed tree a constructor whose
hints are quoted, or written in a module with `from __future__ import annotations`, is no longer
injected; the documented cycle-breaking form `Lazy[Inject["B"]]` fails to register; and a
configuration class ignores the annotated fields of its bases.

Separately, on Python 3.14 `inspect.signature` evaluates annotations by default. A parameter
annotated with a name imported only for type checking therefore makes registration raise
`NameError`, though the container reads only the parameters' names and kinds.

## What Changes

- `get_type_hints_cached` reads hints with `typing.get_type_hints` again. When a name cannot be
  resolved it falls back to the same function's `FORWARDREF` format: that name stays a forward
  reference and every other hint keeps its value.
- The six `inspect.signature` calls that read only parameter names and kinds ask for the
  `FORWARDREF` annotation format, so an unresolvable annotation does not stop them.
- Tests cover a quoted constructor hint, a constructor in a module that postpones annotations, a
  lazy string forward reference that breaks a cycle, a configuration class with inherited fields,
  and registration with a hint imported only for type checking.
- The HTTP adapter's usage note names `HttpStatusError.close`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `core-runtime`: a requirement that the container reads annotations as Python evaluates them.

## Impact

- `di-effect-core`: `typing/type_hints.py`, `computation/marker_contracts.py`, `runtime/cache.py`
  and `runtime/sdk/boundary.py`. `di-effect-data`: `pipeline/plan/runner.py`.
  `di-effect-adapters`: `database/dolphindb/sessions/factory.py`, and the docstring of
  `network/http.py`.
- String annotations and inherited fields behave as they did before Change `python-range-314`. No
  public API changes.
- Out of scope: other uses of `annotationlib` or of the `FORWARDREF` format.
