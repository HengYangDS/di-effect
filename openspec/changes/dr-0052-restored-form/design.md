# Design: Bring the Restored DR-0052 to the beta.16 Record Form

## Context

ETHOS 0.2.0-beta.16's documentation contract (`docs-registry.md`, "The life of a record", item 7)
says a record removed before this form comes back with its front matter brought to the contract's
keys in order, `restored_from`, and the banner. The beta.16 bind restored DR-0052 from `9a63f4e0b`
with the old keys and no `restored_from`. The contract's front matter list is `subject`, `role`,
`state`, `decision_id`, `decision_status`, `date`, `relations`, and `subject` is
`<repository>:decision:<topic>` with the file's topic.

## Goals / Non-Goals

- Goal: DR-0052's front matter matches the contract for a restored record.
- Goal: the index row, DR-0054's rejected alternatives and the CHANGELOG line are accurate.
- Non-goal: migrating other decision records written under earlier releases to the beta.16 keys.
- Non-goal: changing DR-0054's own front matter keys.

## Decisions

### D1. The contract keys in the contract's order

`subject`, `role`, `state`, `decision_id`, `decision_status`, `date`, `relations`; `owner` and
`record_reviewed` are dropped. The registry reads only the listed keys, so the two old keys
were already unused data.

### D2. The subject names the file's topic

`di-effect:decision:publication-to-a-public-forge`, the topic after `dr-0052-`, as the contract's
`subject` row and DR-0053 do.

### D3. `restored_from` is one git-style string

`restored_from: 9a63f4e0b:docs/decisions/dr-0052-publication-to-a-public-forge.md`. The contract
says "a commit and a path" without an example; `9a63f4e0b` is the last commit that held the file
before `1df34f411` removed it, and the registry accepts a relation value as a string or a list of
strings. A later release that parses the value would read this one place.

### D4. One line each for the remaining fixes

The index link returns to the record's title; DR-0054's rejected alternatives gain "A package
index" from DR-0052 (its other alternatives became the decision or no longer apply); the CHANGELOG
says restored and is dated 2026-12-17. The longer row makes Prettier re-pad the index table, whose
output is the canonical layout.

## Risks / Trade-offs

- `restored_from` has no example in the contract and no engine reads it yet. If a later release
  expects another shape, only this line changes.
- Re-padding the index table enlarges the diff; the formatter's output defines it.

## Verification

The repository's checks and unit tests pass on the lane, `openspec validate --strict` passes, and
the full proof of the archive head passes under beta.16.
