# Proposal: Harden Decision Update Ledger

---

## Why

ADR and DEC records now share generated indexes, dependency maps, frontmatter projection, and a
decision update command. The update command still needs a stronger authoring invariant: a semantic
decision update must preserve prior ledger rows and must not silently rewrite history with generic
default text.

---

## What Changes

In scope:

- Require explicit decision-update ledger authority inputs.
- Reject malformed, non-advancing, or duplicate decision versions before writing a record.
- Prepend new ledger rows while preserving prior ledger rows.

Out of scope:

- Rewriting existing ADR or DEC decision prose.
- Adding a new decision-record family.
- Replacing manually authored decision rationale with generated text.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-update-ledger; reuse=extend; change=decision-update
  MUST reject non-advancing or duplicate versions, require explicit ledger authority evidence, and
  prepend ledger rows instead of replacing the latest row; facet:lifecycle=runtime,validation;
  facet:surface=cli,docs; facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Evidence Plan

- Focused unit coverage for ledger preservation, non-advancing versions, duplicate versions, and
  missing explicit update inputs.
- CLI wrapper coverage for the stricter option surface.
- ADR/DEC metadata, decision integrity, OpenSpec, and policy checks before local closeout.
