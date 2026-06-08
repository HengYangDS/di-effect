# Proposal: Examples Taxonomy Proof Rules

---

## Why

The examples tree already has a semantic topology and a structured workflow catalog, but several
rules still live mainly as prose: which roots are allowed under `examples/`, which roots are
forbidden second owners, and how public catalog paths map to physical subject boundaries. Those
rules need to fail early as executable proof so future example edits cannot recreate `solutions/`,
`var/`, fixture, or learning-stage structures.

This change hardens the existing owner model rather than redesigning the examples tree again.

---

## What Changes

In scope:

- Add tests that enforce allowed examples roots, forbidden second-owner/runtime-state directories,
  catalog path existence, and top-level subject alignment.
- Keep the structured examples catalog as the executable inventory owner.
- Extend the live repo ontology governance requirement to require executable topology proof for the
  examples tree.

Out of scope:

- Moving example files between semantic leaves.
- Changing example runtime behavior or proof payload shapes.
- Promoting provider execution, target schedulers, metadata portals, or runtime artifacts into the
  public examples support boundary.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-topology; reuse=extend; change=examples topology
  rules require executable proof for allowed roots, forbidden owner layers, runtime-state rejection,
  and catalog path subject alignment; facet:lifecycle=validation; facet:surface=docs;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `tests/integration/examples/test_examples_index.py`
  - `openspec/specs/repo-ontology-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - No public API change.
  - Future examples additions must satisfy the executable topology contract before closeout.
