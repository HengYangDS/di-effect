# Design: Guideline Route MECE Hardening

---

## Context

The route projection is already generated from `.config/tooling/repo/agent_guide_contract.toml`. The
missing check is not rendering; it is route-shape validation before rendering.

The current checker computes route target membership with a set, which is useful for category checks
but cannot detect duplicates or missing decision pages.

---

## Decision

Extend `_collect_guideline_route_issues` to preserve route row sequence while checking:

1. route step names are unique;
1. route target paths are unique across all route steps;
1. each configured decision path appears exactly once in the route;
1. route targets remain limited to decision or reference material.

Reference paths remain optional route targets because appendices are lookup surfaces, not required
decision pages. If a reference path is routed, it still must be unique and already taxonomy-owned.

---

## Alternatives Rejected

- Require every reference appendix in the route: rejected because appendices are lookup aids and
  would make the route noisy.
- Move route validation into docs auto-block rendering: rejected because rendering is projection;
  validation belongs in the guide contract checker.
- Add a new route schema file: rejected because the guideline taxonomy already has one owner.

---

## Proof Strategy

- Focused unit tests for duplicate route steps, duplicate route targets, and missing decision route
  targets.
- `di-effect control-plane check guide`
- `di-effect docs bundle-guidelines --check`
- OpenSpec validate/archive checks, skill gates, and changed-scope policy.
