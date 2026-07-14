# Design: Pre-Push Target Scope Deletion

---

## Context

The pre-push hook previously produced one path set from `git diff --name-only` and reused it for two
distinct decisions: whether to plan broad validation, and which paths to materialize into the
governance-facts manifest. The first decision must retain deletions; the second describes the target
tree and must exclude them.

---

## Goals / Non-Goals

**Goals:**

- Separate raw push planning scope from target-side governance scope without duplicating push-range
  resolution.
- Preserve conservative planning and fail closed when target-side scope resolution is unavailable.
- Keep the target-side filter aligned with canonical changed-scope materialization.

**Non-Goals:**

- Change remote branch policy, hook bypass controls, or full-policy trigger definitions.
- Add deletion-specific activation-contract exceptions.
- Replace the existing pre-push runtime or its shared governance-manifest authority.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Official change creation, validation, and archive lifecycle through the repository command
    adapter.

- Repo-local extensions retained:

  - The pre-push runtime owns push-range derivation and binds the repository governance-facts
    manifest into downstream proof commands.

- Rejected parallel workflow:

  - Filtering the raw planning scope was rejected because deleted governance or template paths can
    still require conservative full-policy planning even though they cannot appear in target-side
    activation facts.

---

## Decisions

- Keep the existing unfiltered collector for planning and CI-template relevance.
- Add a target-side collector that reuses the same new-branch and update-range resolution with
  `--diff-filter=ACMRT`.
- Store the target-side set separately in pre-push state and use it only for governance-fact
  materialization.
- Fail the hook before semantic gates when raw push scope is known but the target-side collector is
  unavailable; emitting an empty manifest would silently weaken proof.

---

## Risks / Trade-offs

- Two diff projections add small hook complexity. They preserve a necessary semantic boundary and
  share all revision-range logic, so range behavior does not fork.
- A future status-filter change could drift from canonical materialization. Focused tests pin the
  exact `ACMRT` target-side filter and raw-versus-governance split.

---

## Migration Plan

- Run focused hook helper regressions.
- Verify the actual `origin/dev` to submit recovery range retains `.node-version` in raw planning
  scope but excludes it from governance scope.
- Run changed-scope policy, archive through OpenSpec, then publish only through the canonical
  submit-branch flow.

---

## Open Questions

None.
