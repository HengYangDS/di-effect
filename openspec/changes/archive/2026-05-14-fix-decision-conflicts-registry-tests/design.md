# Design: Fix decision conflicts registry tests

---

## Context

Decision record family discovery is registry-backed. The production quality check reads
`docs/_meta/decision_families.toml` to find ADR and DEC records instead of inferring the families
from ad hoc directory presence.

The failing tests built temporary ADR/DEC record trees without that registry. That fixture no longer
represented a valid repository state, so conflict discovery had no decision families to inspect and
returned no findings.

## Approach

Use the existing `seed_decision_family_registry` test helper before each temporary decision record
fixture is evaluated. This keeps the test setup aligned with production discovery and avoids adding
a second implicit discovery path.

## Tradeoffs

- The fix is intentionally test-scoped; production behavior remains fail-closed on missing registry
  metadata.
- The tests become slightly more explicit, but the setup now documents the authority source they
  exercise.
