# Proposal: Derive Agentic Transition Command Text

---

## Why

Full command-literal governance still reported hard-coded public command text across long-run
agentic and transition-pack CLIs. These surfaces are frequently touched by agents, so leaving the
debt in place causes strict push failures late in the loop and increases token cost during repairs.

This change finishes the same registry-derived command-text invariant for the current dual-rail
agentic transition surface set.

---

## What Changes

In scope:

- Replace remaining agentic long-run and transition-pack parser command constants with
  `build_command_plane_tool_text(...)`.
- Replace transition readiness capsule command payload literals with registry-built command text.
- Extend the strict command-literal proof contract to cover the full agentic transition CLI set.

Out of scope:

- Changing command-plane registry paths, tool ids, command arguments, or CLI routing.
- Changing transition readiness, transition profile, long-run checkpoint, workcell, capsule, or
  advice payload schemas beyond command text derivation.

---

## Capabilities

### New Capabilities

No new capability is introduced.

### Modified Capabilities

- `proof-lane-execution`: subject=agentic-transition-command-text; reuse=extend; change=require
  long-run and transition-pack command display text to derive from the command-plane registry rather
  than hard-coded public command strings

---

## Impact

- Affected code/tests:

  - `di-effect repo autonomy longrun`
  - `di-effect repo transition ...`
  - `di-effect repo check policy command-literals`
  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - No public CLI syntax changes.
  - Full command-literal governance can run cleanly before post-change agentic transition work
    touches these files.
