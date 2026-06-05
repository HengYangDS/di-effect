# OpenSpec Profile Repair

- **Status**: Active
- **Last Updated**: 2026-06-05
- **Back**: [Reference Guides Index](README.md)

OpenSpec profile repair is a read-only maintenance workflow over derived routing evidence. It does
not create capability owners, edit capability profiles, or edit the dynamic facet registry.

---

## SSOT Model

Use these sources as the authority layers:

- `openspec/specs/<capability>/spec.md`: normative capability owner and requirements.
- `openspec/specs/<capability>/capability.toml`: capability-local routing metadata, decision axes,
  and recommended facets.
- `.config/tooling/repo/openspec_dynamic_facets.toml`: valid dynamic facet axes and values.
- `di-effect repo openspec routing-signals`: derived evidence from proposal history and live
  metadata.
- `di-effect repo openspec profile-repair plan`: derived maintenance queue over routing evidence.

Only the first three are mutable SSOT locations. Routing signals and repair plans are projections.

---

## Command

Run:

```bash
di-effect repo openspec profile-repair plan
```

Default artifacts:

- `var/artifacts/openspec/profile_repair_plan.json`
- `var/artifacts/openspec/profile_repair_plan.md`

The JSON artifact retains the complete candidate queue. The Markdown artifact is bounded for review.

---

## Candidate Actions

`review_decision_axis` means a valid facet axis appeared with a capability that does not declare the
axis in `decision_axes`. Review whether the affected capability profile should add the axis or keep
the evidence as history.

`review_recommended_facet` means a valid facet value appeared outside the capability profile's
`recommended_facets`. Review whether to add that value to the capability-local profile.

`review_facet_axis_retention` means a declared facet axis has no scanned proposal usage. Review
whether to keep, document, or remove that axis through an explicit OpenSpec change.

---

## Warning-Only Gates

The profile-repair plan reports warning-only gate entries:

- `active_profile_pressure`: active proposal history contains profile pressure.
- `high_history_profile_pressure`: historical pressure repeats enough to deserve triage.
- `unused_declared_facet_axes`: declared facet axes have no scanned proposal usage.

These warnings do not fail the command. Hard failures stay limited to invalid routing evidence,
unknown capability ownership, invalid facet metadata, profile validation errors, or command runtime
errors.

---

## Residual Governance

When profile-repair candidates reach zero, routing signals can still report residual governance
metadata:

- archived invalid facet entries are frozen diagnostics from historical proposal metadata;
- no-history live capabilities are adoption or evidence coverage signals;
- profile-repair candidates and unresolved routes stay separate counters.

Do not rewrite archived proposal text to repair invalid historical facets. Review whether the live
facet registry needs a change, and make any registry mutation through an explicit OpenSpec change.

Do not treat no-history live capabilities as dead capabilities. Review the live capability owner
object and primary invariant before proposing any lifecycle change.

---

## Repair Workflow

1. Run `di-effect repo openspec profile-repair plan`.
1. Review warning entries first, then `high-history`, then `repeated-history`.
1. For profile updates, open an OpenSpec change against the affected capability and edit only its
   `capability.toml`.
1. For registry updates, open an OpenSpec change and edit only
   `.config/tooling/repo/openspec_dynamic_facets.toml`.
1. Leave `single-history` candidates as historical evidence unless active work repeats the pressure.
1. When profile-repair candidates are zero, review routing residual governance separately.
1. Regenerate `di-effect repo openspec routing-signals` and
   `di-effect repo openspec profile-repair plan` after any accepted repair.

Do not add a central facet-capability matrix. Capability ownership remains direct and MECE.
