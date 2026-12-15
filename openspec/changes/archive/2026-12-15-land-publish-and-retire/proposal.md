# Proposal: Record the Delivery Order

## Why

No file states the order of a delivery. "Propose and land a change" stops at the nomination and
"Close a work lane" starts at the retirement, so the publication between them, and the proof's
survival across retirement, belong to nobody. The last round learned four of those steps by
failing them: the publication refused `expect_head_mismatch` because the main checkout had not
been closed out; the ref came from the lane's readiness, which offers only the proposal branch,
and the wrong branch was published; two proof logs went with their worktrees because nothing
said to copy them out; and the wait after a publication existed as a conversation, not a command.

## What Changes

- "Propose and land a change" gains its last step: close the accepted head out on the main checkout,
  then publish with each ref taken from that checkout's own readiness.
- "Close a work lane" gains a first step: copy the proof log out of the lane before retirement
  removes it, and says what retirement takes with it.
- The publication step states its failure branch in the same place: a publication that did not apply
  starts no pipeline, so its exit decides whether anything is waited for.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- `CONTRIBUTING.md` only. No code, setting, accepted requirement or generated file changes.
