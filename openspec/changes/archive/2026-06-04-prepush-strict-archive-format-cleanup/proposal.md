# Proposal: Pre-Push Strict Archive Format Cleanup

---

## Why

Protected branch publication failed in the full strict quality audit after earlier local commits
left formatter drift in archived OpenSpec change documents. The same pre-push run also regenerated
the quality tooling inventory because the composed branch candidate added one more directly covered
surface.

## What Changes

- Format the archived OpenSpec change documents named by strict audit diagnostics.
- Regenerate the quality tooling inventory projection so the covered surface count matches the
  current command graph.
- Record the accumulated archive formatter failure shape in the protected publication proof-lane
  contract.

## Non-Goals

- No content changes to archived OpenSpec decisions.
- No new strict-audit checker.
- No changes to quality inventory coverage semantics.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-archive-format-publication-cleanup; reuse=extend;
  change=protected branch pre-push full policy rejects accumulated Markdown formatter drift across
  archived OpenSpec changes before remote mutation.
