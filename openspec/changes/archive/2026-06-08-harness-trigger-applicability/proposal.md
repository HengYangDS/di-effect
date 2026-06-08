# Proposal: Harness Trigger Applicability

---

## Why

The harness map already declares review triggers, but the repository did not yet enforce whether a
changed harness surface had actually handled those triggers. That left a gap between the map's
machine-readable intent and closeout behavior: a task could change `skills/`, OpenSpec, MCP, proof
lanes, or other mapped harness surfaces without touching the harness map or archiving rationale that
shows the trigger was considered.

Review triggers should remain evidence routing, not a second lifecycle authority. The missing piece
is changed-scope applicability: when a changed path intersects a mapped harness surface, closeout
must carry explicit trigger handling evidence.

## What Changes

- Add `repo check governance agent-harness-trigger-applicability` as a changed-scope governance
  check.
- Match changed paths against `surface_families[*].canonical_paths` in
  `docs/_meta/agent_harness_surface_map.json`.
- Require review-trigger handling evidence when a mapped harness surface changes.
- Treat harness map/dossier updates or archived OpenSpec rationale as handling evidence.
- Add the check to the policy catalog so fast/local changed-scope runs receive base/head and target
  paths.

## Non-Goals

- Do not mutate repository state or auto-create OpenSpec changes.
- Do not inspect, delete, or close unrelated task worktrees.
- Do not turn external harness analogues into authority.
- Do not require `var/**` runtime artifacts to participate in trigger applicability.
