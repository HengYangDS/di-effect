# Proposal: OpenSpec Spec Topology Quality

---

## Why

OpenSpec validation already checks individual spec layout, proposal routing metadata, capability
profiles, taxonomy projections, and read-only control-plane audit evidence. It still lacks a focused
topology diagnostic for repeated requirement or scenario names inside the live spec graph.

That leaves a recurring MECE/SSOT/DRY gap: two facets can look covered because a scenario title
exists, while duplicate titles blur ownership and make delta review ambiguous.

---

## What Changes

In scope:

- Add read-only live spec topology diagnostics for duplicate requirement and scenario headings.
- Distinguish duplicates within one capability from duplicate scenario titles across capabilities.
- Surface topology findings through reusable validation helpers so CLI gates and audit consumers can
  reuse one contract.
- Add focused regression tests and document the validation contract in the `openspec-validation`
  capability.

Out of scope:

- Rewriting existing spec content solely to rename historical headings.
- Changing official OpenSpec CLI semantics.
- Adding automatic spec mutation or capability splitting behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-spec-topology-quality; reuse=extend;
  facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local; change=repo-local
  validation exposes read-only live spec topology diagnostics for duplicate requirement and scenario
  ownership.
- `kernel`: subject=kernel-scenario-topology-titles; reuse=reuse; facet:lifecycle=validation;
  facet:surface=docs; facet:authority=repo-local; change=blank live scenario headings receive
  traceable titles so topology diagnostics can run cleanly.
- `runtime-readiness`: subject=runtime-readiness-scenario-topology-titles; reuse=reuse;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local; change=duplicated live
  scenario headings receive distinct titles without changing requirement behavior.
- `agent-surface-contracts`: subject=agent-surface-scenario-topology-titles; reuse=reuse;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local; change=duplicated live
  scenario headings receive distinct titles without changing requirement behavior.

---

## Impact

- Affected code/tests:

  - OpenSpec spec validation helpers.
  - Focused unit tests for OpenSpec validation checks.
  - The `openspec-validation` capability spec.

- Interfaces, migrations, or operational risks:

  - The diagnostics are read-only and do not mutate live specs.
  - Existing official OpenSpec commands remain the lifecycle authority.
