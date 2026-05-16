# Proposal: strict-push-command-literals-repair

---

## Why

Strict branch publication advanced to command-literal validation and found a changed command surface
that hard-coded its public command text. The repair should derive that display text from the tracked
command-plane registry.

---

## What Changes

In scope:

- Replace the autonomy coordination status default command text with
  `build_command_plane_tool_text(...)`.
- Preserve the registered semantic tool id and CLI parser behavior.

Out of scope:

- Changing command registration or command path semantics.
- Changing the command-literal policy.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-command-literals; reuse=extend; change=Strict push
  proof repairs derive command display text from the command-plane registry; facet:surface=cli;
  facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.autonomy.coordination_status`

- Interfaces, migrations, or operational risks:

  - No CLI behavior change is intended; parser `prog` text remains the registered public command.
