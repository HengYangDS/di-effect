# Proposal: Pre-Push Full Policy Timing Budget

---

## Why

Pre-push timing telemetry feeds the skill opportunity scanner. A full policy publication gate can
take materially longer than ordinary serial routing, but the hook records it under the generic
`serial_steps` stage. That makes the evidence loop imprecise: `skill-scan` can surface an `evaluate`
residual without preserving whether the pressure came from routing glue or from the protected
full-policy gate.

The fix should improve evidence classification without weakening publication proof. Expanding the
generic serial budget would hide the residual instead of naming the governed stage that produced it.

---

## What Changes

In scope:

- Give the triggered full-policy pre-push step a dedicated `policy_full` timing stage.
- Add a separate `policy_full` budget row while keeping the existing total, Docker gate, ordinary
  serial, and template budgets.
- Keep the full policy command and protected publication ordering unchanged.
- Add focused tests for the full-policy stage key and budget defaults.

Out of scope:

- Creating a new skill.
- Changing `skill-scan` category mapping.
- Reducing full-policy coverage or replacing `full-cached` with a changed-only substitute.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=pre-push-timing-evidence; reuse=extend; change=full policy
  publication timing uses a dedicated stage and budget row; facet:surface=cli

---

## Impact

- Affected code/tests:

  - `.githooks/_pre_push/entrypoint.py`
  - `.githooks/_pre_push/planning/step_builders/semantic.py`
  - `.githooks/_pre_push/runtime/state.py`
  - `tests/unit/di_effect_tooling/repo/test_githooks_command_plane.py`
  - `tests/unit/di_effect_tooling/repo/test_githooks_real_files.py`

- Interfaces, migrations, or operational risks:

  - No public CLI option changes.
  - Hook timing JSONL gains a `policy_full` stage in the existing `stage_seconds` payload.
  - Material full-policy overruns remain visible through timing warnings and timing enforcement.
