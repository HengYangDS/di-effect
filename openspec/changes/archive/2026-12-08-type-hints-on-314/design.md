# Design

## Context

See `proposal.md` for why and the spec delta for the obligation. `typing.get_type_hints` evaluates
string annotations, including strings inside subscripts, in the defining module's namespace and
merges a class's annotations with those of its bases; on Python 3.14 it also takes a `format`
argument. `annotationlib.get_annotations` does neither of the first two. Under PEP 649 a module
without `from __future__ import annotations` evaluates annotations lazily, so an unquoted name
imported only under `TYPE_CHECKING` is legal and fails only when the annotation is evaluated.

The parameter parser reads a hint that is neither a marker nor a marked type as unmarked; a plain
string and a top-level forward reference both take that path. A marker whose argument is a forward
reference, such as `Inject[ForwardRef('X')]`, is read as a marker, and registering it fails because
its target is not a type.

## Goals / Non-Goals

**Goals:**

- Hints read as Python's own `typing.get_type_hints` reads them, wherever the names resolve.
- An unresolvable name affects only the parameter whose annotation contains it.

**Non-Goals:**

- Resolving names imported only for type checking; such a parameter stays unmarked, as it was when
  the former fallback returned the annotation's string.
- Changing how markers are parsed.

## Decisions

### D1 — `typing.get_type_hints`, and one forward reference per unresolvable annotation

The primary read is `typing.get_type_hints(target)`, the call used before Change
`python-range-314`, and only its successful reads are cached: `functools.cache` keeps no result for
a call that raises, so a name defined after a first read resolves on a later one. On `NameError`
the reader reads the hints again in the `FORWARDREF` and `STRING` formats. A hint that is, or has
among its arguments, a forward reference becomes one forward reference for its whole source text;
every other hint keeps its value, and a `ClassVar` keeps its form so that a configuration class
still recognises a class attribute. The parser reads that forward reference as unmarked, as it
read the string that the reader returned before Change `python-range-314` on Python 3.12 and 3.13,
where such a name had to be quoted.

Alternatives:

- `annotationlib.get_annotations`, landed in `python-range-314`, loses string evaluation and
  inherited annotations.
- Its `STRING` format alone turns every hint into a string, so a resolvable `Inject[T]` beside an
  unresolvable name stops being injected.
- The `FORWARDREF` result as it stands leaves `Inject[ForwardRef('X')]`, which fails registration.
- Raising a contract error for a marker whose target cannot be resolved would make code that
  registers today fail; whether it should is a separate decision from this repair.
- Reading `__annotations__`, the fallback before `python-range-314`, evaluates the annotations
  under PEP 649 and raises the same `NameError`.

### D2 — Signature reads that need only names and kinds ask for forward references

`inspect.signature` evaluates annotations unless told otherwise. The six calls on callers'
callables read parameter names, kinds and bindings only, so each passes
`annotation_format=Format.FORWARDREF`; the injector's call, in `injectable_parameters`, is the one
that made registration fail.

### D3 — `HttpStatusError.close` stays with the caller

This answers the same review of Change `python-range-314`, which made a caller that discards an
urllib error close it. The alternative, reading and closing the body inside `send_http_request` and
keeping the bytes on the error, would read every error body whether or not anyone wants it, and
would change the cause that a caller raises on. The rule stays with the caller and the module's
usage note now states it.

### D4 — Corrections to the record of Change `python-range-314`

Its decision 6 justified the move to `annotationlib` by the fallback alone; the reason does not
hold for the primary read, which D1 restores. Its decision 7 says that `except A, B:` without
parentheses was examined and left; in fact the formatter wrote that form in 41 `except` clauses of
that Change, with the same meaning under PEP 758. The archived record stays as written; this design
carries the correction, and the Ruff configuration's comment on `TC001` to `TC003` now names the
current reader.

## Risks / Trade-offs

- [A forward reference where a string used to be] → A consumer that tests `isinstance(hint, str)`
  would see a difference in the fallback; none in this repository does, and the parser reads both
  as unmarked.
- [A marker that names an unresolvable type is not injected and raises nothing] → The parameter
  keeps its default or, without one, is handled as any unmarked parameter without a default. This
  is the behaviour before Change `python-range-314` on Python 3.12 and 3.13; on 3.14, 0.5.0 raised
  `NameError` instead.
- [Fallback reads are not cached] → A callable with an unresolvable name costs two reads on each
  call of the reader; callables without one are read once and cached, as before.
