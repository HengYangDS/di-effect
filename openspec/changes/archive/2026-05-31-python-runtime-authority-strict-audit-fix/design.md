# Design: Python Runtime Authority Strict Audit Fix

---

## Context

The CI runtime policy checker receives a parsed Python portability runtime authority object from the
existing authority loader. The object has the needed fields, but its concrete class is private to
the authority loader module. Importing that private class would couple the checker to an
implementation detail; typing the parameter as `Any` keeps behavior working but fails full strict
audit.

---

## Decision

Declare a local private `Protocol` in the CI runtime policy checker for the exact fields consumed by
the checker:

- `floor`
- `default`
- `portability_lanes`
- `tool_targets`

The protocol preserves the current module boundary, avoids exposing or importing a private loader
class, and satisfies strict-audit typing without adding a new public API.

---

## Rejected Alternatives

- Export the authority loader's private runtime class: rejected because the checker only needs a
  structural field contract and the loader class does not need to become public API.
- Keep `Any` and suppress the audit: rejected because protected branch publication must remain
  strict-audit clean.
