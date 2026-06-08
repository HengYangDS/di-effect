# Proposal: Examples Output Scope Convergence

---

## Why

Cataloged public examples still have hand-written console output scopes in several modules. That
keeps the example identity duplicated between the module path and string literals, which makes moves
and catalog changes easier to desynchronize.

This change converges public examples that emit console output on the shared module-derived output
helper and adds a regression test so new public examples do not reintroduce hard-coded emitter
names.

---

## What Changes

In scope:

- Update cataloged public examples to use `example_module_output(__name__)` when they need console
  output.
- Add a test that rejects direct `example_output(...)` usage in cataloged public Python examples.
- Extend repo ontology governance with the public example output-scope invariant.

Out of scope:

- Rewriting private support module emitters.
- Changing payload examples that use `emit_payload_summary(...)` at `__main__` boundaries.
- Changing example workflow selection or proof kinds.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-output-scope; reuse=extend;
  change=cataloged public Python examples derive console output scopes from their module identity
  instead of hard-coded emitter literals; facet:lifecycle=implementation; facet:surface=docs;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `examples/core/**`
  - `tests/integration/examples/test_examples_index.py`
  - `openspec/specs/repo-ontology-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - No public API change.
  - Console log names for changed public examples remain under `di-effect.examples.*` but are
    derived from module names.
