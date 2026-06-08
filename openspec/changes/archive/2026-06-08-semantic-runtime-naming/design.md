# Design: Semantic Runtime Naming

---

## Context

The repository already forbids alias shells and retired wrappers. A broad rename therefore has to
move callers to the canonical concrete modules directly, not leave `support` packages as forwarding
surfaces.

---

## Decisions

1. Use `cli.runtime` as the CLI helper package name.
   It names the executable role directly and avoids treating runtime command helpers as generic
   support code.

2. Rename proof helper modules by role.
   Fixture builders, doubles, output capture, task git lifecycles, and proof assertions should have
   names that describe the proof role they serve.

3. Keep archive/history stable.
   Historical records may mention retired names as evidence, but active code, tests, and live specs
   should not depend on them.

---

## Validation

- Changed Python files must pass Ruff.
- Module-layout, semantic naming, identifier review, generic-private-slab, and retired-term checks
  must pass on the changed scope.
- Focused tests covering renamed runtime and proof surfaces must pass.
