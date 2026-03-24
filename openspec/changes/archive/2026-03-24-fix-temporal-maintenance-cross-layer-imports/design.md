# Design: Fix temporal maintenance cross-layer imports

---

## Context

Temporal maintenance scripts currently rely on static imports that cross repository layer boundaries. That keeps the scripts working, but it violates the architecture policy and makes Temporal maintenance depend directly on modules that should remain behind runtime or adapter boundaries.

---

## Goals / Non-Goals

**Goals:**

- Remove static cross-layer imports from the targeted Temporal maintenance scripts.
- Preserve runtime behavior by resolving the same collaborators through runtime module loading.
- Keep the integration env constant lookup aligned with the same boundary discipline.

**Non-Goals:**

- Redesign Temporal workflow contracts.
- Introduce new scheduler features.
- Expand the change into unrelated Temporal refactors.

---

## Decisions

- Replace the offending static imports with runtime module loading in the targeted scripts so the execution path stays flexible but policy-compliant.
- Resolve integration env constants through runtime tooling lookup instead of hard-coded literals.
- Keep the change localized to the Temporal maintenance entrypoints and their tests.

---

## Risks / Trade-offs

- [Risk] Runtime module loading can fail later than import time. -> Mitigation: keep local fallbacks and validate the scripts through unit tests.
- [Risk] Refactoring boundary access can change exception behavior. -> Mitigation: preserve the existing call contract and run the Temporal test suite after the patch.

---

## Migration Plan

1. Replace the static imports in the targeted maintenance scripts with runtime loading hooks.
1. Update the integration constant path to use runtime tooling lookup.
1. Re-run cross-layer import checks and Temporal-related tests.
