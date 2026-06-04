# Proposal: Pre-Push Strict Audit Cleanup

---

## Why

Protected branch publication failed in the full pre-push strict-quality audit after several local
task commits had already passed narrower changed-scope checks. The failed surfaces were stale
strict-audit residue from earlier unpublished commits: untyped local test helper functions in a
Cyclopts runtime test and Markdown formatter drift in an archived OpenSpec proposal.

## What Changes

- Add explicit annotations to the local fake functions used by the Cyclopts runtime helper test.
- Reformat the archived typed-completion-claims proposal with the repository Markdown formatter.
- Record the strict-audit regression shape in the proof-lane OpenSpec surface.

## Non-Goals

- No change to Cyclopts runtime behavior.
- No change to typed completion claim semantics.
- No change to pre-push policy selection.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=prepush-strict-audit-cleanup; reuse=extend; change=full pre-push
  strict-quality audits reject untyped test helper functions and archived Markdown formatter drift
  before protected branch publication.
