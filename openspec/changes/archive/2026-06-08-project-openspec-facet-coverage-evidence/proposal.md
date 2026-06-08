# Proposal: OpenSpec Facet Coverage Evidence

---

## Why

Capability profiles and the dynamic facet registry already define the inputs for facet coverage,
but validation reports coverage gaps without preserving a first-class derived evidence
matrix. That makes it harder to inspect which capability/profile/facet relationship produced a
gap and leaves future reporting surfaces tempted to recreate the same logic.

This change adds a single derived coverage matrix for capability profile facet evidence while
keeping ownership truth in live specs, profile support metadata, and the tracked dynamic facet
policy.

---

## What Changes

In scope:

- Derive capability-by-facet coverage matrix rows from `capability.toml` profiles and the tracked
  dynamic facet coverage policy.
- Make `di-effect repo openspec check capability-profiles` report matrix row and gap counts.
- Reuse matrix evidence for existing coverage validation messages.
- Add focused regression coverage and update the accepted `taxonomy-governance` spec.

Out of scope:

- Introducing a central facet-to-capability ownership matrix.
- Changing allowed dynamic facet axes or values.
- Mutating historical archives or automatically repairing profiles.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=openspec-facet-coverage-evidence; reuse=extend;
  facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local; change=facet
  coverage evidence is derived as a matrix from existing SSOT inputs without becoming ownership
  truth.

---

## Impact

- Affected code/tests:

  - OpenSpec capability profile coverage matrix helper.
  - Capability profile validation and CLI reporting.
  - Focused coverage matrix and CLI tests.
  - The `taxonomy-governance` capability spec and archived change record.

- Interfaces, migrations, or operational risks:

  - The public `di-effect repo openspec check capability-profiles` command remains the entry point.
  - Existing live profiles should continue to pass; the matrix only exposes derived evidence.
