# Proposal: repair-openspec-profile-single-history-facets

---

## Why

The high-history and repeated-history profile repair batches removed all warning-level and repeated
advisory pressure. The remaining profile-repair queue contains 33 single-history candidates. Each
candidate appears once in archived proposal evidence, so occurrence count alone is not enough to
mutate live profile metadata.

This batch performs semantic triage over those single-history candidates. A candidate is accepted
only when the archived facet preserves the live capability owner object, primary invariant, and
existing facet vocabulary.

---

## What Changes

In scope:

- Add semantically accepted single-history `recommended_facets` values to capability-local profiles.
- Add semantically accepted single-history `decision_axes` to capability-local profiles when the
  archived facet axis is stable for that capability.
- Refresh the derived OpenSpec taxonomy overview after profile edits.
- Keep routing signals and profile-repair artifacts as derived projections, not SSOT.

Out of scope:

- Rewriting archived proposal history.
- Editing the dynamic facet registry.
- Introducing a central facet-to-capability ownership matrix.
- Treating single-history pressure as an automatic mutation rule.
- Publishing a `task/*` branch remotely.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=openspec-profile-single-history-repair; reuse=extend;
  change=capability-local profiles may absorb semantically accepted single-history facet pressure
  after owner-object and invariant review, while derived repair artifacts remain advisory;
  facet:lifecycle=validation,authoring; facet:surface=schema; facet:authority=repo-local;
  facet:consumer=agent,human

---

## Impact

- Affected profile SSOT files:

  - `openspec/specs/agent-surface-contracts/capability.toml`
  - `openspec/specs/architecture-modeling/capability.toml`
  - `openspec/specs/data-platform/capability.toml`
  - `openspec/specs/document-lifecycle/capability.toml`
  - `openspec/specs/ir-governance/capability.toml`
  - `openspec/specs/kernel/capability.toml`
  - `openspec/specs/layer-direction/capability.toml`
  - `openspec/specs/mcp-configuration-governance/capability.toml`
  - `openspec/specs/openspec-validation/capability.toml`
  - `openspec/specs/package-isolation/capability.toml`
  - `openspec/specs/pipeline-ir/capability.toml`
  - `openspec/specs/proof-baseline/capability.toml`
  - `openspec/specs/proof-lane-execution/capability.toml`
  - `openspec/specs/provider-boundaries/capability.toml`
  - `openspec/specs/repo-ontology-governance/capability.toml`

- Interfaces, migrations, or operational risks:

  - Profile repairs reduce advisory pressure but do not change normative capability ownership.
  - The profile-repair queue should drop accepted single-history candidates while warnings remain
    zero.
