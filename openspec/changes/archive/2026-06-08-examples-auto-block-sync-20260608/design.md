# Design

---

## Boundary

`EXAMPLE_CATALOG` remains the fact owner. The `example_docs` module owns the Markdown projection
shape, and `di-effect docs auto-blocks` only delegates to that renderer for block replacement. This
keeps the generated examples tables under one catalog-backed renderer instead of adding a second
table builder in the auto-block runtime.

## Marker Compatibility

The examples documents already use `<!-- DOC-AUTO: <id>:start -->` markers. The auto-block control
runtime now preserves that marker shape when it exists and keeps the existing marker shape for all
other registered blocks. New blocks without an existing marker still use the canonical
`<!-- DOC-AUTO: <id> -->` form.

## Proof

Focused unit tests cover the new render registrations and marker compatibility. The examples
integration tests assert the rendered public catalog and proof matrix blocks match the
catalog-backed projection with auto-block framing.
