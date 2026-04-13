# Design: Document task-ref archive helper inventory

______________________________________________________________________

## Context

The canonical invocation and operator workflow are already documented in the runbook registry and
the local-first worktree guides. The remaining drift is narrower: the Git helper family index in
[`scripts/README.md`](../../../../scripts/README.md) still does not list the new archive command.

The previous direct doc edit proved the repository policy boundary: this path is treated as a
governed helper-inventory surface, so the sync needs an explicit OpenSpec change instead of an
ad hoc one-line edit.

______________________________________________________________________

## Decisions

1. Keep the implementation scope to `scripts/README.md`.

   - The runbook registry remains the canonical invocation surface.
   - This change only closes the remaining helper-inventory discovery gap.

1. Reuse the canonical local-first wording already established in the runbook registry.

   - The helper inventory should describe archive-first behavior and optional deletion without
     restating the full workflow.
   - This avoids a second divergent explanation of the same command.

______________________________________________________________________

## Consequences

- Positive:

  - canonical helper inventory and runbook guidance stay aligned
  - operators can discover the supported task-ref cleanup command from either entry surface

- Negative:

  - `scripts/README.md` remains a maintained index rather than a generated view
