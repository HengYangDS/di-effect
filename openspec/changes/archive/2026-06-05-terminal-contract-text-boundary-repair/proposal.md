# terminal-contract-text-boundary-repair

---

## Why

The terminal architecture overclaim scanner reads active documentation to reject current-support
claims for target-design frameworks. Its behavior is correct, but the implementation crossed the
repo text IO boundary by reading files directly with `Path.read_text(...).splitlines()`.

That mistake reached pre-push because the commit fast path does not run the full text-boundary
policy gate. The repair keeps the scanner behavior unchanged while routing file line reads through
the canonical stdlib text helper that the full policy already enforces.

---

## What Changes

- Route terminal framework overclaim scanning through `di_effect_stdlib.io.text.read_lines`.
- Keep existing scanner outputs and skip-path behavior unchanged.
- Add a data-platform delta that makes terminal contract scanners part of the canonical text IO
  boundary.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=terminal-contract-text-boundary-repair; reuse=extend; change=terminal
  architecture contract scanners read active documentation through canonical text IO helpers while
  preserving target-design overclaim diagnostics; facet:surface=docs; facet:consumer=hybrid

---

## Impact

- Active-doc overclaim checks keep their existing user-facing messages.
- Full policy should no longer fail on direct text-boundary usage in terminal contract helpers.
