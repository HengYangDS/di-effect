# Design: Current LTS Design-Prep Absorption Batch

---

## Context

`di-effect repo autonomy execution-capsule` now combines coordination, dual-rail readiness, and
design-prep queue state into a bounded continuation payload. With governance and capability slices
landed, the next machine-selected action is a design-prep design-fact absorption batch.

---

## Goals / Non-Goals

**Goals:**

- Close current-LTS design-fact owner-surface batches through auditable tracked resolutions.
- Preserve the retained design-prep worktree as a read-only quarry.
- Keep implementation candidates visible until they receive dedicated proofed slices.

**Non-Goals:**

- Do not copy files from the retained design-prep worktree.
- Do not mutate, delete, or close out the locked design-prep worktree.
- Do not promote post-LTS or target backend material into current support.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive current-lts-design-prep-absorption-batch --yes`

- Repo-local extensions retained:

  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `di-effect repo task-branch design-prep-terminal`
  - `di-effect repo task-branch design-prep-slices`

- Rejected parallel workflow:

  - Copying branch-local quarry files into dev is rejected because live specs, rules, skills, and
    docs already own current authority and the resolution ledger is the auditable closeout surface.

---

## Decisions

- Extend `control-plane-coordination` rather than adding a new capability because design-prep
  resolution policy already belongs to coordination and worktree-safe closeout.
- Use filtered prefix resolutions with classification, top-level, and OpenSpec-requirement guards so
  only useful design facts close; py36 candidate implementation paths remain queued.
- Treat live operations docs, OpenSpec specs, rule files, and skill manifests as owner truth, with
  retained design-prep variants preserved as evidence only.

---

## Risks / Trade-offs

- Broad prefixes can hide future design-fact variants if filters are too loose. Mitigation: require
  exact classification/top-level/OpenSpec filters and prove py36 candidates do not match.
- Closing design facts does not implement candidate code. Mitigation: leave py36 candidate package
  and test slices open in the capsule queue.

---

## Migration Plan

- Add filtered tracked resolution rows.
- Add focused resolution tests.
- Validate OpenSpec, design-prep slice output, and execution capsule output.
- Archive the change through official OpenSpec lifecycle before task closeout.

---

## Open Questions

- None for this batch; remaining py36 candidate slices require separate proofed implementation work.
