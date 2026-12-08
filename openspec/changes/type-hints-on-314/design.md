# Design

## Context

See `proposal.md` for why and the spec delta for the obligation. `typing.get_type_hints` evaluates
string annotations, including strings inside subscripts, in the defining module's namespace and
merges a class's annotations with those of its bases; on Python 3.14 it also takes a `format`
argument. `annotationlib.get_annotations` does neither of the first two. Under PEP 649 a module
without `from __future__ import annotations` evaluates annotations lazily, so an unquoted name
imported only under `TYPE_CHECKING` is legal and fails only when the annotation is evaluated.

The parameter parser treats a hint that is neither a marker nor a marked type as unmarked; a plain
string and a top-level forward reference both take that path.

## Goals / Non-Goals

**Goals:**

- Hints read as Python's own `typing.get_type_hints` reads them, wherever the names resolve.
- An unresolvable name affects only the parameter it annotates.

**Non-Goals:**

- Resolving names imported only for type checking; such a parameter stays unmarked, as before.
- Changing how markers are parsed.

## Decisions

### D1 — `typing.get_type_hints`, with its `FORWARDREF` format as the fallback

The primary read is `typing.get_type_hints(target)`, the call used before Change
`python-range-314`. On `NameError` the reader calls it again with `format=Format.FORWARDREF`: every
resolvable hint keeps its value and each unresolvable name becomes a forward reference, which the
parser treats as unmarked, as it treated the string the former fallback returned. Alternatives:
`annotationlib.get_annotations` (landed in `python-range-314`) loses string evaluation and
inherited annotations; its `STRING` format turns every hint into a string, so a resolvable
`Inject[T]` beside an unresolvable name stops being injected; reading `__annotations__`, the fallback
before `python-range-314`, evaluates the annotations under PEP 649 and raises the same `NameError`.

### D2 — Signature reads that need only names and kinds ask for forward references

`inspect.signature` evaluates annotations unless told otherwise. The six calls on callers'
callables read parameter names and kinds only, so each passes
`annotation_format=Format.FORWARDREF`; the injector's call, in `injectable_parameters`, is the one
that made registration fail.

### D3 — `HttpStatusError.close` stays with the caller

Change `python-range-314` made a caller that discards an urllib error close it. The alternative,
reading and closing the body inside `send_http_request` and keeping the bytes on the error, would
read every error body whether or not anyone wants it, and would change the cause that a caller
raises on. The rule stays with the caller and the module's usage note now states it.

### D4 — Corrections to the record of Change `python-range-314`

Its decision 6 justified the move to `annotationlib` by the fallback alone; the reason does not
hold for the primary read, which D1 restores. Its decision 7 says that `except A, B:` without
parentheses was examined and left; in fact the formatter wrote that form in 40 `except` clauses of
that Change, with the same meaning under PEP 758. The archived record stays as written; this design
carries the correction.

## Risks / Trade-offs

- [A forward reference where a string used to be] → A consumer that tests `isinstance(hint, str)`
  would see a difference in the fallback; none in this repository does, and the parser treats both
  as unmarked.
