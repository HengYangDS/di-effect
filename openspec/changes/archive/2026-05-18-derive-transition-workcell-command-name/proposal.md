# Proposal: Derive Transition Workcell Command Name

---

## Why

Strict branch publication treats public command text as command-plane registry truth. The transition
workcell advice surface introduced a parser default with a hard-coded public command string, which
would drift if the registered command path changes.

This change keeps the command surface registry-derived so the advice card remains publishable under
strict push governance.

---

## What Changes

In scope:

- Replace the transition workcell CLI parser default command string with registry-built display
  text.
- Extend the strict command-literal proof contract with an explicit transition workcell scenario.

Out of scope:

- Changing command-plane registry data, tool ids, or CLI routing.
- Changing transition workcell, capsule, or advice-card payload semantics.

---

## Capabilities

### New Capabilities

No new capability is introduced.

### Modified Capabilities

- `proof-lane-execution`: subject=transition-workcell-command-text; reuse=extend; change=require
  transition workcell parser command text to derive from the command-plane registry builder rather
  than a hard-coded public command string

---

## Impact

- Affected code/tests:

  - `di-effect repo transition workcell`
  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - No public CLI syntax changes.
  - Strict push command-literal governance can validate the workcell command surface without a local
    exception.
