# Tasks: close-openspec-profile-repair-loop

---

## Status

- State: archived
- Progress: 17/17 completed
- Last Updated: 2026-06-05

---

## Change Preparation

- [x] 0.1 Confirm profile-repair command scope.
- [x] 0.2 Confirm warning-only gate behavior.
- [x] 0.3 Confirm SSOT and no-auto-mutation boundaries.

---

## Implementation

- [x] 1.1 Add profile-repair planning helpers.
- [x] 1.2 Add `repo openspec profile-repair plan` CLI.
- [x] 1.3 Register the command-plane group and command.
- [x] 1.4 Add artifact defaults for profile-repair plan outputs.
- [x] 1.5 Add OpenSpec profile repair runbook documentation.
- [x] 1.6 Add command/runbook references to existing inventory surfaces.
- [x] 1.7 Preserve warning-only behavior for profile pressure gates.

---

## Validation

- [x] 2.1 Add focused unit coverage for planner payload and Markdown.
- [x] 2.2 Add focused CLI coverage for artifact generation.
- [x] 2.3 Add command-plane help coverage for the new command.
- [x] 2.4 Run focused tests and lint.
- [x] 2.5 Run OpenSpec validation gates.
- [x] 2.6 Run profile-repair plan against live repo data.
- [x] 2.7 Prepare local task closeout after archive.
