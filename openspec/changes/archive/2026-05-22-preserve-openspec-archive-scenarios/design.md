# Design: Preserve OpenSpec Archive Scenarios

---

## Decision

Keep official OpenSpec as the lifecycle authority, but wrap its successful archive mutation with a
repo-local preservation pass. The pass treats pre-archive live spec scenarios as retained truth for
`## MODIFIED Requirements` deltas unless the delta explicitly declares removal or rename semantics.

---

## Merge Rule

For each live requirement touched by a modified delta:

- Keep the post-archive requirement header and body.
- For scenarios that existed before and still exist after archive, keep the post-archive version.
- For scenarios that existed before but disappeared, restore the pre-archive scenario block.
- Append newly added post-archive scenarios after retained scenarios.

The wrapper then runs `di-effect repo openspec check live-spec-diff` as the final guard.

---

## Boundaries

- The preservation pass is static Markdown surgery; it never executes OpenSpec validation by itself.
- Explicit removal or rename deltas remain authoritative and are not auto-preserved.
- The guard remains fail-closed if preservation is incomplete or a live spec change lacks matching
  delta scope.
