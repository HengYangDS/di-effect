# Proposal: repair-openspec-profile-repeated-history-facets

---

## Why

The high-history profile repair batch removed all warning-level candidates. The remaining repeated
history queue contains 16 capability-local profile gaps that appear at least twice in archived
proposal evidence. These are stable enough to repair in capability profiles while keeping single-use
history visible for dedicated single-history review.

---

## What Changes

In scope:

- Add confirmed repeated-history `recommended_facets` values to capability-local profiles.
- Add confirmed repeated-history `decision_axes` to capability-local profiles where the axis itself
  is repeatedly used.
- Refresh the derived OpenSpec taxonomy overview after profile edits.
- Keep single-history candidates as advisory evidence for dedicated single-history batches.

Out of scope:

- Rewriting archived proposal history.
- Editing the dynamic facet registry.
- Turning profile pressure into a blocking gate.
- Introducing central facet-capability ownership truth.
- Publishing a `task/*` branch remotely.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=openspec-profile-repeated-history-repair; reuse=extend;
  change=capability-local profiles must absorb confirmed repeated-history decision-axis and
  recommended-facet repairs without changing live capability ownership; facet:lifecycle=validation,
  authoring; facet:surface=schema; facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected profile SSOT files:

  - `openspec/specs/change-lifecycle/capability.toml`
  - `openspec/specs/control-plane-coordination/capability.toml`
  - `openspec/specs/data-platform/capability.toml`
  - `openspec/specs/document-lifecycle/capability.toml`
  - `openspec/specs/kernel/capability.toml`
  - `openspec/specs/openspec-validation/capability.toml`
  - `openspec/specs/provider-boundaries/capability.toml`
  - `openspec/specs/runtime-readiness/capability.toml`

- Interfaces, migrations, or operational risks:

  - Profile repairs reduce advisory pressure but do not change normative capability ownership.
  - The profile-repair queue should drop repeated-history candidates to zero while retaining
    single-history candidates for dedicated single-history triage.
