# Proposal: examples-public-shape-normalization-20260606

## Why

The examples topology and workflow catalog now reflect the current semantic roots, but several
public examples still described themselves as `Contracts Layer` or `Architecture Layer` material.
Those labels are historical posture, not current subject ownership, and they leak through console
output for users running the examples workflow.

The same drift appears in a few support details: provider defaults preserved a production-shaped
database name, pipeline DSL guidance described the builder chain as a fluent API, and factor
scheduler support prose still framed the example as a quantitative platform scenario rather than a
bounded data-platform workflow.

---

## What Changes

- Replace obsolete architecture/posture wording in the affected core public examples.
- Normalize the first public docstring batch around responsibility, usage, and boundary fields.
- Remove stale support wording/defaults that leak through public example execution.
- Add focused tests that reject obsolete example posture terms and preserve the normalized docstring
  shape for the converted public examples.
- Extend repo-ontology-governance with an explicit public example shape scenario.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-public-shape-normalization; reuse=extend;
  change=public example source and runtime output use current semantic subject/proof wording rather
  than retired architecture posture labels; facet:lifecycle=implementation,validation;
  facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=agent,human

---

## Non-Goals

- Moving examples into a different topology.
- Creating compatibility modules for old example paths.
- Promoting private `_...` support modules into public navigation.
- Completing every remaining public docstring normalization in this slice.
