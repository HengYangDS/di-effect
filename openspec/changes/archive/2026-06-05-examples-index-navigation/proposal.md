# Proposal: examples-index-navigation

---

## Why

The examples topology has converged on semantic roots, but the lookup index still behaved like a
flat file list. That makes the new physical contract harder to read: data-platform leaves are hidden
inside one long table, and several public entrypoints are missing while private support boundaries
are only implied.

The navigation surface should preserve the same owner logic as the tree itself. A reader should
resolve a top-level subject first, then a leaf, then the public entrypoint for that leaf. Runtime
state and private helper paths must remain excluded from the lookup surface.

---

## What Changes

In scope:

- Rewrite `examples/index.md` around top-level subjects, core entrypoints, pipeline DSL entrypoints,
  and data-platform leaves.
- Add missing public entrypoints that were absent from the old flat table.
- Keep private `_...` paths and feature-store support directories out of the public lookup surface.
- Align adjacent example navigation docs with path-link guidance for `examples/`.

Out of scope:

- Moving example files or changing the already accepted examples topology.
- Changing example runtime behavior, workflow command semantics, or data-platform support claims.
- Adding compatibility paths for the retired flat example roots.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-navigation-index; reuse=extend; change=examples
  navigation surfaces resolve public entrypoints through top-level semantic subjects and
  data-platform leaves without promoting private support paths or tracked runtime state;
  facet:lifecycle=implementation,validation; facet:surface=docs; facet:consumer=human,agent;
  facet:authority=repo-local

---

## Impact

- Affected docs:

  - `examples/index.md`
  - `examples/README.md`
  - `examples/reference.md`

- Affected specs:

  - `openspec/specs/repo-ontology-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - No example module paths change.
  - No command behavior changes.
  - The index becomes stricter about public entrypoints and does not list private helper modules.
