# Design: rank-openspec-profile-repair-candidates

---

## Context

The repository now reports facet pressure against capability-local profiles. That evidence answers
"what was used outside the profile", but it still leaves maintainers to infer what kind of repair
is worth considering.

The higher-level model should preserve three single sources of truth:

- live capability ownership remains `openspec/specs/<capability>/spec.md`;
- capability-local routing metadata remains `openspec/specs/<capability>/capability.toml`;
- allowed dynamic facet axes and values remain `.config/tooling/repo/openspec_dynamic_facets.toml`.

Profile repair candidates are therefore a derived review projection over those sources, not a new
authority.

---

## Goals / Non-Goals

**Goals:**

- Convert raw facet pressure into explicit candidate actions for maintainers.
- Preserve full evidence in JSON and keep Markdown bounded for routine review.
- Distinguish active pressure from repeated historical pressure.
- Keep all candidates advisory and owner-preserving.

**Non-Goals:**

- Automatically modify capability profiles.
- Add a facet-by-capability ownership matrix.
- Treat one-off historical pressure as a failure.
- Change official OpenSpec lifecycle semantics.

---

## Decisions

- Store candidates inside `facet_pressure.profile_repair_candidates` so their derivation remains
  visibly tied to pressure evidence.
- Use action values rather than prose-only labels:

  - `review_decision_axis`
  - `review_recommended_facet`
  - `review_facet_axis_retention`

- Use review priorities rather than severity:

  - `active` when the pressure includes active proposals;
  - `high-history` when archived/history pressure is high;
  - `repeated-history` when archived/history pressure repeats;
  - `single-history` for one-off history;
  - `unused-axis` for declared registry axes with no usage.

- Keep JSON complete and limit Markdown rows so the report is readable.

---

## Risks / Trade-offs

- Risk: candidate actions could be mistaken for automatic profile edits.
  Mitigation: spec language and action names remain review-oriented.
- Risk: candidate rows duplicate pressure rows.
  Mitigation: pressure remains raw evidence; candidates are a derived maintenance projection with
  priorities and targets.
- Risk: thresholds can overemphasize historical volume.
  Mitigation: active pressure receives a distinct priority, and all proposal paths remain available
  in JSON for review.

---

## Migration Plan

- Extend facet-pressure usage buckets with active and archived counts.
- Derive profile-repair candidates from existing pressure rows.
- Render a bounded Markdown candidate table.
- Add focused tests for payload shape, priority classification, and Markdown truncation.
- Validate and archive through official OpenSpec lifecycle commands.

---

## Open Questions

- None.
