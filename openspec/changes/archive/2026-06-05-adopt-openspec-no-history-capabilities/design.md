# Design: adopt-openspec-no-history-capabilities

---

## Context

Routing residual governance classifies live capabilities without scanned proposal history as
adoption signals. That classification prevents false ownership failures, but it does not itself
create proposal history.

The three no-history capabilities already have live specs and stable profiles. This batch adds
small, capability-local adoption requirements so each capability has meaningful archived proposal
evidence without rewriting archive history.

---

## Decisions

- Modify only the three live capability specs.
- Do not edit `capability.toml`; the chosen facets are already present in each capability profile.
- Do not edit `.config/tooling/repo/openspec_dynamic_facets.toml`; all selected facets are valid.
- Preserve archived proposals unchanged.
- Treat the adoption signal as cleared only after routing artifacts show no no-history live
  capabilities.

---

## Risks / Trade-offs

- Risk: adoption requirements can become generic. Mitigation: each requirement binds to the
  capability's owner object and primary invariant.
- Risk: adding history only for routing could create empty governance churn. Mitigation: each
  requirement adds a concrete maintenance rule used by subsequent proof and OpenSpec reviews.
- Risk: new metadata could create profile pressure. Mitigation: use only profile-recommended facet
  axes and values.

---

## Migration Plan

- Add OpenSpec deltas for `evidence-thresholds`, `mcp-bridge-contracts`, and
  `official-surface-reuse`.
- Validate the active change.
- Regenerate routing and profile-repair artifacts.
- Archive the change.
- Validate that no-history live capabilities are zero, profile-repair candidates are zero, and
  unresolved routes remain zero.

---

## Open Questions

- None.
