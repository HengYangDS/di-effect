# Design: Accelerate Hosted CI Routing

---

## Context

Hosted GitLab runs every declared non-scheduled lane through a shared bootstrap before the job body
can decide whether work is relevant. Hosted GitHub had extra `needs: policy` edges even though the
dependent jobs do not consume policy artifacts. The safe optimization point is job scheduling and
dependency graph shape, not weakening proof commands.

---

## Goals / Non-Goals

**Goals:**

- Skip unrelated hosted GitLab heavyweight lanes before runner startup.
- Preserve full proof for schedules, manual/API/triggered runs, and tags.
- Preserve always-on policy, precommit, and secrets scanning.
- Start independent hosted lanes without artificial policy-stage waits.

**Non-Goals:**

- Turning CI off for pushes.
- Replacing policy or secrets scanning with changed-only shortcuts.
- Adding external path-filter actions or a second CI orchestration layer.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Existing `proof-lane-execution` capability.

- Repo-local extensions retained:

  - `di-effect ci templates sync` remains the projection authority for hosted CI files.
  - `di-effect ci gitlab-local` and `glab ci lint` remain hosted GitLab validation surfaces.

- Rejected parallel workflow:

  - A separate generated path-filter script was rejected because GitLab `rules:changes` already owns
    pre-runner path routing and keeps the policy visible in the hosted YAML.

---

## Decisions

- Use GitLab job-level `rules:changes` for heavyweight lanes so irrelevant jobs do not enter the
  pipeline.
- Keep non-push sources fail-closed by running heavyweight lanes for schedules, manual/API/triggered
  runs, and tags.
- Use `needs: []` for independent GitLab heavyweight lanes so stage order remains descriptive but
  does not serialize execution.
- Remove GitHub `needs: policy` edges where jobs do not consume policy outputs.
- Prefer existing lockfiles for hosted Python bootstrap where the job already has a lock-compatible
  runtime.

---

## Risks / Trade-offs

- Path lists can drift as the repository grows. The mitigation is a focused unit test that asserts
  every heavyweight GitLab lane has both conservative source rules and changed-path routing.
- Running independent jobs earlier can spend runner time before policy fails. The mitigation is that
  push/MR path rules reduce unrelated heavy work and the safety floor still fails the pipeline.

---

## Migration Plan

- Update hosted CI templates.
- Regenerate hosted CI projections.
- Add targeted template-policy tests.
- Validate template sync, GitLab lint, focused tests, and fast policy.

---

## Open Questions

- None.
