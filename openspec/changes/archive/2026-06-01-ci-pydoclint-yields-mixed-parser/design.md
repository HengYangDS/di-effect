# Design: CI Pydoclint Yields Mixed Parser

---

## Decision

Keep the fix inside the existing pydoclint compatibility adapter. The adapter should derive
`many_yields` from the parser's raw `meta` list rather than from `many_returns`, because mixed
`docstring_parser` installs can expose a fork `DocstringYields` class that is not a subclass of the
base `DocstringReturns` class.

## Rationale

`many_returns` is a derived projection. It is correct for base parser classes, but it is not stable
across overlapping wheel file ownership. The raw `meta` list is the shared source all parser shapes
append to, and the `is_generator` flag is the semantic discriminator pydoclint needs for yield
sections.

The first CI failure was an import-preparation gap. The second failure is a projection gap inside
the test contract. Both belong to the same adapter owner; adding another wrapper or changing CI
would leave the underlying mixed parser shape unmodeled.

## Proof

The focused proof must construct an existing `DocstringYields` class that is not a
`DocstringReturns` subclass and verify that `many_yields` keeps both generator return metadata and
fork-style yield metadata.
