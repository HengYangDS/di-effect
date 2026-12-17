# Design: Bring the Old-Form Decision Records to the beta.16 Record Form

## Context

The beta.16 documentation contract's front-matter table lists `subject`, `role`, `state`,
`decision_id`, `decision_status`, `date` and `relations`, "in this order, and no other", and its
examples show `subject` as `<repository>:decision:<topic>`, the topic being the file name after
`dr-NNNN-`. The previous Change, `dr-0052-restored-form`, brought the restored DR-0052 to this
form, and DR-0053 was written in it.

Of the 45 record files, 43 keep a front matter written under earlier releases: `relations` before
`decision_id`, `subject: di-effect:decision:dr-NNNN`, and an `owner` key; 39 of them also keep
`decision_changed` and `record_reviewed`. All 43 are `accepted`, every one carries the title
`# DR-NNNN: Title` and the five sections with authored rationale, and neither the old subject
strings nor the old keys appear in any tracked file outside these front matters. DR-0054 is one
of the 43 and its Evidence and Revisit does not name the decider by role; its Decision section
says "The owner decided on 2026-12-16". The registry reads only `subject`, `role`, `state`,
`relations`, `decision_id` and `decision_status`, so the old keys go unreported.

## Goals / Non-Goals

- Goal: every file in `docs/decisions/` has the contract's front-matter keys in the contract's
  order, with the file's topic as `subject`.
- Goal: DR-0054's Evidence and Revisit names the deciding role.
- Non-goal: the form of the index `docs/decisions/README.md`.
- Non-goal: the ADR and DEC records removed before this form, which the contract's "Nothing
  leaves" rule would restore.
- Non-goal: any change to a record's ruling or body sections.

## Decisions

### D1. The contract keys in the contract's order

`subject`, `role`, `state`, `decision_id`, `decision_status`, `date`, `relations`. `owner`,
`decision_changed` and `record_reviewed` are dropped, as the DR-0052 restore dropped `owner` and
`record_reviewed`: the registry reads none of them, and the deciding role stays written in
"Evidence and Revisit".

### D2. The subject names the file's topic

`di-effect:decision:<topic>`, the topic after `dr-NNNN-`, as DR-0052 and DR-0053 do. No other
tracked file names an old `di-effect:decision:dr-NNNN` subject.

### D3. DR-0054 names its deciding role

Its Evidence and Revisit gains "The repository owner took the decision on 2026-12-16.", the
wording DR-0049 uses for the same role, so the role the dropped `owner` field named is still
written where the contract asks for it.

### D4. Bodies stay as they are

All 43 carry the five sections in order and no status or date line, so the body allowance of the
contract's form Change is not needed. The change tables inside Evidence and Revisit stay: they
record amendments of a record and are not a status line.

## Risks / Trade-offs

- `decision_changed` and `record_reviewed` leave the tree; Git history keeps them.
- The index README stays in its older form until that form and the removed records are decided.

## Verification

`ethos lane format --check` on every changed file passes; `openspec validate --strict` passes;
the full proof of the archive head passes under beta.16.
