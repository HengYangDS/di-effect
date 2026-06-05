# Design: derive-authoring-facet-policy-path

---

## Context

The dynamic facet loader owns the canonical policy path constant. Authoring-surface regression
coverage should use that constant instead of a filename-only string, because the full path is the
actual SSOT contributors need to follow.

---

## Goals / Non-Goals

**Goals:**

- Reuse `OPENSPEC_DYNAMIC_FACETS_POLICY_PATH` in authoring-surface tests.
- Require authoring surfaces to mention the canonical tracked policy path.
- Avoid duplicating policy identity in test-local literals.

**Non-Goals:**

- Move the dynamic facet policy file.
- Change coverage policy semantics.
- Change proposal validation runtime behavior.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Official validate and archive commands remain lifecycle authority.

- Repo-local extensions retained:

  - Repo-local dynamic facet policy loading remains the authority for policy path identity.

- Rejected parallel workflow:

  - Filename-only test literals are rejected because they can pass when an authoring surface no
    longer points to the canonical tracked path.

---

## Decisions

- Import `OPENSPEC_DYNAMIC_FACETS_POLICY_PATH` in the authoring-surface regression test.
- Keep the existing policy token derivation unchanged.

---

## Risks / Trade-offs

- Low risk: test assertion and spec guard only.

---

## Migration Plan

- Update the regression test, live spec scenarios, and archive the change.

---

## Open Questions

- None.
