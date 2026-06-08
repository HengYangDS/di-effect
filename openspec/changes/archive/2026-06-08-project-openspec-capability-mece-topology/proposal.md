# Proposal: OpenSpec Capability MECE Topology

---

## Why

Capability profiles define routing questions, decision axes, and recommended facets. Existing
validation rejects recommended facet axes that are not listed in `decision_axes`, but it does not
reject the inverse gap: a decision axis with no recommended facet values.

That leaves a MECE/SSOT/DRY gap because an axis can be declared as routing-relevant while no
profile-local facet vocabulary explains how maintainers should use it.

---

## What Changes

In scope:

- Require each capability profile `decision_axes` entry to have a matching `recommended_facets`
  entry.
- Keep the existing validation that rejects recommended facet axes outside `decision_axes`.
- Add focused regression coverage.
- Update the accepted `openspec-validation` spec.

Out of scope:

- Changing dynamic facet registry semantics.
- Changing proposal facet coverage policy.
- Automatically adding recommended facet values to profiles.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-capability-mece-topology; reuse=extend;
  facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local; change=capability
  profile validation requires decision axes and recommended facet axes to stay bidirectionally
  closed.

---

## Impact

- Affected code/tests:

  - OpenSpec capability profile validation helper.
  - Focused capability profile validation tests.
  - The `openspec-validation` capability spec and archived change record.

- Interfaces, migrations, or operational risks:

  - Current live capability profiles already satisfy the new rule.
  - The public `di-effect repo openspec check capability-profiles` command remains unchanged.
