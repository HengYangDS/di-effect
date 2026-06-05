# Proposal: examples-public-docstring-normalization-20260606

## Why

The examples catalog had become the executable public-entrypoint owner, but module docstring shape
was still only partially normalized. Some public examples declared responsibility, usage, and
boundary, while most cataloged public entrypoints still carried bespoke prose.

Several narrative examples also returned implicitly from `main()`. That works as a Python script,
but it leaves public runner behavior less explicit than the examples current-state contract
requires.

---

## What Changes

- Normalize every cataloged public Python example module docstring around responsibility, usage, and
  boundary.
- Promote the public-shape integration test from the first normalized batch to the full catalog.
- Make remaining narrative `main()` functions return explicit exit codes.
- Add a public-runner test that every cataloged `main()` returns either deterministic payload data
  or an explicit exit code.
- Update the examples current-state plan to record this Phase 2 closure.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-public-docstring-normalization; reuse=extend;
  change=cataloged public examples now all declare responsibility, usage, and boundary, and public
  runners expose deterministic payload or exit-code behavior; facet:lifecycle=implementation,
  validation; facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=agent,human

---

## Non-Goals

- Moving examples into a different topology.
- Promoting private `_...` implementation modules to public navigation.
- Adding provider execution, provider persistence, target engines, schedulers, metadata portals, or
  model registries to the supported examples boundary.
