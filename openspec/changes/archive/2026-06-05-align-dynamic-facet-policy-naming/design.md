# Design: align-dynamic-facet-policy-naming

---

## Context

The shared dynamic facet coverage policy lives in
`.config/tooling/repo/openspec_dynamic_facets.toml`.
Capability profile validation and active proposal validation both load it through
`load_dynamic_facet_coverage_policy()`.

---

## Decisions

1. Keep public callable names unchanged to avoid needless API churn.
2. Update docstrings and module usage text so the shared loader is not described as
   capability-profile-only.
3. Guard the wording with focused unit coverage because this is an SSOT naming and maintenance
   hazard, not a parser behavior change.

---

## Validation Plan

- Run focused dynamic facet loading tests.
- Run OpenSpec change completeness, spec delta, live spec, taxonomy, and official validation gates.
- Let commit hooks run module layout, prose, and scoped policy checks.
