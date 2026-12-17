# Proposal: Bring the Old-Form Decision Records to the beta.16 Record Form

## Why

ETHOS 0.2.0-beta.16's documentation contract (`docs-registry.md`, "Where and what") fixes a
decision record's front matter to `subject`, `role`, `state`, `decision_id`, `decision_status`,
`date` and `relations`, in that order and no other, with `subject` written as
`<repository>:decision:<topic>` from the file's topic; it also asks "Evidence and Revisit" to name
who decided, by role. Forty-three records written before the bind keep the old key order, name
their subject `di-effect:decision:dr-NNNN`, and carry `owner`, and 39 of them also
`decision_changed` and `record_reviewed`. DR-0054 keeps the old order and keys too, and its
`owner` field is the only place its deciding role is named. The registry accepts these files, so
no gate reports the drift; the contract asks for the form.

## What Changes

- The front matter of the 43 old-form records takes the contract's keys in the contract's order:
  `subject: di-effect:decision:<topic>`, `relations` last, and `owner`, `decision_changed` and
  `record_reviewed` removed. Bodies stay unchanged.
- DR-0054 takes the same form, and its Evidence and Revisit names the repository owner as the
  decider.

Out of scope: the form of `docs/decisions/README.md`, and the earlier ADR and DEC records removed
before this form, which the contract's "Nothing leaves" rule would bring back.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The Change brings records to the documentation contract's form; no requirement changes.

## Impact

- `docs/decisions/`.
