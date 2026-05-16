# Proposal: strict-push-process-lifecycle-repair

---

## Why

Strict branch publication advanced to CLI surface policy and found two changed repo surfaces that
still launched `git` through direct `subprocess.Popen`. The repo already has canonical command
execution helpers, so the strict push repair should move those calls behind the governed process
boundary.

---

## What Changes

In scope:

- Route autonomy coordination git probes through `run_command`.
- Route design-prep ledger git probes through `run_timed_command` so the existing timeout behavior
  remains explicit.
- Keep existing failure semantics: unsuccessful git probes still return an empty string.

Out of scope:

- Changing task-branch, autonomy, or git probe behavior beyond process boundary ownership.
- Changing branch publication policy.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-process-lifecycle; reuse=extend; change=Strict push
  proof repairs route process execution through canonical command helpers instead of direct process
  primitives; facet:surface=cli; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.autonomy.coordination_status`
  - `di_effect_tooling.repo.task_branch.design_prep_ledger`

- Interfaces, migrations, or operational risks:

  - Runtime output semantics should remain unchanged; process launch ownership moves to canonical
    helpers.
