# Design: align-specs-readme-facet-coverage

---

## Context

Active proposal validation already requires dynamic facet coverage from
`.config/tooling/repo/openspec_dynamic_facets.toml`. The capability taxonomy README remained an
older authoring surface that treated proposal facets as optional. The fix is a projection alignment:
the README should describe the same SSOT policy that the validator and proposal templates already
use.

---

## Goals / Non-Goals

**Goals:**

- Make the capability taxonomy README describe active proposal facet coverage as mandatory.
- Preserve the rule that facet metadata is additive routing context, not ownership truth.
- Add a regression test so this authoring surface cannot drift from the policy again.

**Non-Goals:**

- Change the dynamic facet registry.
- Change proposal validation behavior.
- Add a second proposal-specific coverage policy.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Official validate and archive commands remain the lifecycle authority.

- Repo-local extensions retained:

  - The tracked dynamic facet registry and coverage policy remain the SSOT for repo-local proposal
    facet coverage.

- Rejected parallel workflow:

  - A separate taxonomy README coverage rule is rejected because it would duplicate
    `.config/tooling/repo/openspec_dynamic_facets.toml`.

---

## Decisions

- Treat `openspec/specs/README.md` as an authoring surface for active proposal capability bullets:
  it provides routing instructions and must project mandatory coverage policy.

---

## Risks / Trade-offs

- Low risk: the change narrows documentation to match existing validation and adds regression
  coverage.

---

## Migration Plan

- Update the README, live specs, and authoring-surface test in one change.

---

## Open Questions

- None.
