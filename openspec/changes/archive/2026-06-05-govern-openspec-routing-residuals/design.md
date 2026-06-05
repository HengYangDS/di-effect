# Design: govern-openspec-routing-residuals

---

## Context

The profile repair queue is empty, but routing evidence still reports residual counts. Those counts
mix two categories that need different handling:

- archived invalid facet metadata records vocabulary that did not match the tracked facet registry;
- no-history live capabilities record capabilities that have live specs but no scanned proposal
  routes.

Neither category should cause archive rewrites or capability splits. Routing artifacts should expose
the categories explicitly so operators can distinguish residual governance from repair work.

---

## Decisions

- Add `residual_governance.archive_facet_metadata` to routing JSON with archived and active invalid
  facet counts plus the preservation handling.
- Add `residual_governance.live_capability_adoption` with the no-history capability list and
  adoption handling.
- Add `residual_governance.profile_repair_state` so residual governance remains separate from
  profile repair and unresolved routing.
- Render the new block in Markdown.
- Keep the existing summary counters and topology health fields stable.

---

## Risks / Trade-offs

- Risk: a new JSON block can be mistaken for a validation gate. Mitigation: name it governance
  metadata and preserve existing pass/fail behavior.
- Risk: archived invalid facet metadata could invite history rewrites. Mitigation: the spec and
  guide require preserving archived proposal text.
- Risk: no-history capabilities could be treated as dead capabilities. Mitigation: classify them as
  adoption signals that require owner/invariant review before any lifecycle decision.

---

## Migration Plan

- Extend routing snapshot payload construction and Markdown rendering.
- Update focused unit tests.
- Add OpenSpec deltas for validation artifact shape and taxonomy semantics.
- Update the profile-repair guide.
- Regenerate routing and profile-repair artifacts.
- Validate, archive, commit, and close out locally.

---

## Open Questions

- None.
