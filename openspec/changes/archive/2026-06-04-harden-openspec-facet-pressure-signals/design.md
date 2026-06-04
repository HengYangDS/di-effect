# Design: harden-openspec-facet-pressure-signals

---

## Context

The live OpenSpec taxonomy already keeps direct capability ownership MECE. Facets are optional
dynamic context, and active proposals only need facet axes and values to resolve through the
tracked registry. Routing-signal generation reports invalid facet metadata, facet coverage by axis
and value, unresolved routes, no-history capabilities, and active-only capabilities.

The missing layer is advisory pressure against capability-local profiles. A valid facet can still
be surprising for a capability when the axis is absent from `decision_axes` or the value is not
listed under `recommended_facets`.

---

## Goals / Non-Goals

**Goals:**

- Preserve direct capability ownership as the only live normative owner.
- Add derived facet-pressure diagnostics to the existing routing-signal payload.
- Keep diagnostics advisory and review-oriented, not automatic split or merge decisions.
- Reuse capability-local profiles and the tracked facet registry.

**Non-Goals:**

- Require every active proposal to declare all recommended facets.
- Add an exhaustive facet-to-capability coverage matrix.
- Normalize or rewrite archived proposal text.
- Introduce a second central capability registry.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/proposal.md`
  - `openspec/changes/<slug>/specs/<capability>/spec.md`
  - `openspec validate`
  - `openspec archive`

- Repo-local extensions retained:

  - `di-effect repo openspec routing-signals`
  - capability-local `openspec/specs/<capability>/capability.toml`
  - tracked dynamic facet registry at `.config/tooling/repo/openspec_dynamic_facets.toml`

- Rejected parallel workflow:

  - A central facet coverage registry is rejected because capability-local profiles already own
    routing metadata and a central matrix would duplicate taxonomy truth.

---

## Decisions

- Add a `facet_pressure` section to the routing-signal payload instead of changing existing
  `facet_coverage` semantics. This keeps current consumers stable while making the new review
  signals visible in one payload section.
- Classify pressure at the resolved capability, axis, value, and proposal-entry level. This gives
  maintainers enough evidence to decide whether to update a profile, update the facet registry, or
  leave the usage as one-off history.
- Count pressure in `summary` and `topology_health`, but keep it non-blocking. The signal should
  drive review, not force a topology rewrite.

---

## Risks / Trade-offs

- Risk: Additional Markdown sections could be mistaken for required coverage gates.
  Mitigation: Label the section as facet pressure and keep the spec language advisory.
- Risk: Historical archived entries may produce many valid-but-unrecommended rows.
  Mitigation: Include proposal paths and counts so maintainers can separate one-off history from
  recurring pressure.

---

## Migration Plan

- Extend routing-signal snapshot construction with profile-aware facet pressure collection.
- Render the new section in Markdown with stable empty-state fallbacks.
- Add focused tests for snapshot payloads, summary counts, topology health, and Markdown rendering.
- Regenerate routing-signal evidence after implementation if the command is available.

---

## Open Questions

- None.
