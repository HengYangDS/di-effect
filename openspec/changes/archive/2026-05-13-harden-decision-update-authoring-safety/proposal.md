# Proposal: Harden Decision Update Authoring Safety

---

## Why

`di-effect docs decision update` now owns ADR/DEC semantic-version writes. The remaining weak point
is pre-write authority: an operator can request a new version without stating the version they
reviewed, and the command writes immediately without a first-class preview mode. That makes stale
mental state hard to detect when multiple local edits, agents, or rebases touch the same decision
record.

Decision updates should behave like deliberate authority events. The command must prove the caller
is advancing from the current semantic version, allow review before mutation, and reject placeholder
ledger evidence that would make changelog history look more precise than it is.

---

## What Changes

In scope:

- Require `--from-version` on every decision update.
- Fail if `--from-version` does not match the record's current `Decision Version`.
- Add `--dry-run` so callers can validate and preview the update without editing files or refreshing
  derived artifacts.
- Reject placeholder or generic authority/evidence text before writing a ledger row.
- Update ADR/DEC operating guidance and command-plane examples for the stricter authoring contract.

Out of scope:

- Rewriting existing ADR or DEC decision prose.
- Adding a new decision-record family.
- Replacing the existing manual rationale sections with generated text.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-update-authoring-safety; reuse=extend; change=decision
  update MUST require caller-declared source version, support no-write preview, and reject generic
  ledger evidence before mutating ADR/DEC primary records; facet:lifecycle=runtime,validation;
  facet:surface=cli,docs; facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Evidence Plan

- Focused runtime coverage for source-version mismatch, missing source version, dry-run no-write,
  and generic evidence rejection.
- CLI wrapper coverage for the new option surface.
- Command-plane and docs inventory checks for the updated public example.
- OpenSpec, decision, and policy checks before local closeout.
