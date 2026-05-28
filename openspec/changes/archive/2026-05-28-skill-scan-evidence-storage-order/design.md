# Design: Skill Scan Evidence Storage Order

---

## Decision

Evidence storage audit ordering now uses stable report posture:

1. Decision size class rank, such as `>=10MB`, `>=1MB`, or `<1MB`.
1. Status rank, with `projection_candidate` before known `bounded` streams and generic `small`
   streams.
1. Repo-relative path.

Exact byte counts remain available where they are actionable: projection candidate rows. Known
bounded streams continue to expose stable size classes and bounded reader strategy rather than exact
volatile counters.

---

## Alternatives

- Regenerate artifacts after every remote evidence append: rejected because it preserves the
  volatility bug and makes `--check` noisy.
- Sort every stream by path only: rejected because it hides the decision size tiers that make the
  audit useful.
- Add a projection or database for this case: rejected because the issue is report determinism, not
  query capability.
