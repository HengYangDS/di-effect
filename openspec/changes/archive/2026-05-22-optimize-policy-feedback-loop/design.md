# Design: Optimize Policy Feedback Loop

---

## Context

The slow loop came from fail-late proof ordering and split policy-profile authority. Generated
artifact drift, registry drift, MCP evidence drift, Markdown formatting, and import style can be
detected cheaply, but they were not grouped as the first diagnostic surface. Full policy cache
controls also existed as copied environment blocks, so pre-push and CI publication paths could drift
from local full-policy intent.

---

## Goals / Non-Goals

**Goals:**

- Surface deterministic drift and evidence blockers before slower policy groups.
- Single-source full-policy cache semantics through reusable profile environment sets.
- Make strict pre-push, local CI, and hosted GitHub/GitLab policy lanes invoke the same full cached
  profile.
- Refresh MCP service evidence at the policy step that validates that evidence.
- Preserve full-policy coverage and fail-closed profile resolution.

**Non-Goals:**

- Reduce required quality gates or CI coverage.
- Introduce a second publication or closeout workflow.
- Use cache hits to hide changed inputs, changed policy, or missing evidence.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change artifacts under `openspec/changes/<slug>/`.
  - Delta specs under `openspec/changes/<slug>/specs/<capability>/spec.md`.
  - Official validation and archive lifecycle through `di-effect repo openspec official ...`.

- Repo-local extensions retained:

  - Policy step catalog and profile TOML remain the repository-owned proof-lane control surface.
  - CI template generation remains the repository-owned projection for hosted GitHub and GitLab.
  - Pre-push command planning remains the protected publication gate projection.

- Rejected parallel workflow:

  - A separate "fast closeout" workflow was rejected because it would split authority. The same
    policy graph is retained and reordered/projected so failures move earlier without reducing proof
    obligations.

---

## Decisions

- Route the change to `proof-lane-execution`: the invariant is how proof lanes order, project,
  cache, and report policy execution. CI and hook files are projections, not separate owners.
- Add a `Triage` group before slower policy groups. It contains high-signal deterministic checks
  whose failure usually invalidates downstream proof evidence.
- Introduce named profile `env_sets`. Profiles compose these sets and may override locally; unknown
  set names fail closed.
- Add `full-cached` as the single full-policy profile for publication-grade cached execution. It
  keeps `mode=full` and only enables cache-backed accelerators that preserve repository-wide scope.
- Pass `--profile full-cached` from strict pre-push full policy, local full CI pipeline, and hosted
  GitHub/GitLab generated policy jobs.
- Run MCP service-evidence validation with `--refresh` so stale or absent service evidence is found
  inside the policy step instead of as a late manual repair loop.

---

## Risks / Trade-offs

- Cache configuration can become implicit if copied into callers again: profile env sets keep the
  contract single-sourced and tests assert caller projection.
- Triage can create a perception of reduced coverage: tests assert ordering and the full selected
  step list still remains available.
- MCP refresh can add small overhead to evidence checks: the cost is bounded and cheaper than
  discovering stale evidence after a long full-policy run.

---

## Migration Plan

- Update policy profile runtime to resolve named env sets before profile-local overrides.
- Update pre-push, CI pipeline builders, and hosted templates to pass `--profile full-cached` for
  full policy.
- Regenerate hosted CI templates and quality tooling inventory.
- Add focused unit coverage for profile inheritance, policy listing order, command construction, CI
  pipeline steps, and pre-push command planning.
- Validate OpenSpec, generated artifacts, focused tests, and changed-scope policy.

---

## Open Questions

- None.
