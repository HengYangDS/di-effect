# Proposal: OpenSpec Delta Archive Consistency

---

## Why

After an OpenSpec change is archived, the archived delta spec becomes the durable explanation for
why the live capability spec changed. Existing guards verify live spec scope and accidental scenario
deletion, but changed archived delta specs are not checked against live requirement headings.

That leaves a closeout gap: a `--skip-specs` archive or manual archive edit can leave `ADDED`,
`MODIFIED`, `REMOVED`, or `RENAMED` requirement semantics inconsistent with the live spec that now
owns the behavior.

---

## What Changes

In scope:

- Check changed archived delta specs against their current live capability spec.
- Require archived `ADDED` and `MODIFIED` requirement titles to exist in the live spec.
- Require archived `REMOVED` requirement titles to be absent from the live spec.
- Require archived `RENAMED` requirement targets to exist in the live spec.
- Add focused regression coverage and update the accepted `openspec-validation` spec.

Out of scope:

- Scanning all historical archives.
- Rewriting archived changes or live specs automatically.
- Changing official OpenSpec archive semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-delta-archive-consistency; reuse=extend;
  facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local; change=changed
  archived delta specs are checked against live requirement semantics before closeout.

---

## Impact

- Affected code/tests:

  - `di-effect repo openspec check live-spec-diff`.
  - Focused live-spec-diff regression tests.
  - The `openspec-validation` capability spec and archived change record.

- Interfaces, migrations, or operational risks:

  - The guard remains read-only.
  - The check is bounded to archived delta specs in the current changed path set, so existing
    historical archive drift remains diagnostic inventory rather than retroactive failure.
