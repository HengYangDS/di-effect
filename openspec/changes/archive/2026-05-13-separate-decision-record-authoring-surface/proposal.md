# Proposal: Separate Decision Record Authoring Surface

---

## Why

ADR and DEC records now share semantic versions, ledgers, generated indexes, dependency maps, and
implementation-link checks. Their mutating update command still lived under
`di-effect docs check quality`, which made the validation surface responsible for changing primary
records. That weakens the meaning of checks: a check lane should prove the current tree, while an
authoring lane may intentionally create a new decision event.

The command-plane contract should make that distinction visible. Decision updates are authored
version events with evidence and changelog impact. They belong under a decision-record authoring
surface, not under a quality-check family.

---

## What Changes

In scope:

- Introduce `di-effect docs decision update` as the canonical ADR/DEC authoring command.
- Move the decision-update runtime out of the documentation quality namespace.
- Remove the mutating `decision-update` command from `di-effect docs check quality`.
- Register the new command-plane group and public example.
- Preserve existing update invariants for explicit version, date, class, authority delta, evidence,
  ledger preservation, and generated artifact refresh.

Out of scope:

- Rewriting existing ADR or DEC decision prose.
- Changing read-only ADR/DEC metadata, code-link, or integrity checks.
- Adding compatibility forwarding shells for the retired check-family command.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-authoring-surface; reuse=extend; change=decision
  record mutation MUST live under a decision-record authoring command surface while documentation
  quality checks remain read-only validation surfaces; facet:lifecycle=runtime,validation;
  facet:surface=cli,docs; facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Evidence Plan

- Focused command-wrapper coverage for `di-effect docs decision update`.
- Runtime coverage proving decision-update behavior still preserves ledgers and rejects regressive
  events after the namespace move.
- Command-plane registry coverage for the new `docs.decision` public surface.
- OpenSpec and repository policy checks before local closeout.
