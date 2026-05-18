# Proposal: Derive Transition Payload Command Text

---

## Why

The transition command surfaces now derive parser display text from the command-plane registry, but
some bounded payloads still assembled recommended command strings by hand. Those payloads are read
by humans and agents as continuation instructions, so drift there has the same practical cost as
parser text drift.

This change finishes the command-text convergence for transition next-action, template, and
readiness context payloads.

---

## What Changes

In scope:

- Build transition explain and plan next-action command strings from registered command-plane tool
  ids.
- Build transition template source metadata and readiness deep-context command text from the
  command-plane registry.
- Preserve existing public command syntax and payload field names.

Out of scope:

- Changing transition profile planning behavior, execution behavior, registry paths, or tool ids.
- Changing local validation command entries that intentionally use the repository `./di-effect`
  launcher form.

---

## Capabilities

### New Capabilities

No new capability is introduced.

### Modified Capabilities

- `proof-lane-execution`: subject=transition-payload-command-text; reuse=extend; change=require
  transition continuation payloads to derive public command text from the command-plane registry
  when they expose registered command invocations

---

## Impact

- Affected code/tests:

  - `di-effect repo transition explain-profile`
  - `di-effect repo transition plan`
  - `di-effect repo transition profile-template`
  - `di-effect repo transition readiness`
  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - No public CLI syntax changes.
  - Agent-facing next-action text remains synchronized with command-plane registry changes.
