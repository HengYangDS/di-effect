# Design: Retire missing-target doc links

______________________________________________________________________

## Context

The remaining doc-link failures after archive cleanup are not one more automation bug. They are
content debt from documents that mention local-only or runtime-generated paths as if those targets
were tracked repository files.

The repository should not invent placeholder files under `.ai/` or `var/` only to satisfy Markdown
link validation. Those paths are useful as literals, but they are not durable repo navigation
targets.

______________________________________________________________________

## Decisions

1. Replace dead `.ai/...` and `var/...` links with literal code path references.

   - This preserves the exact path information readers need.
   - It avoids promising a clickable tracked target when no such file exists.

1. Keep Markdown links only for tracked repository targets.

   - Live repo files and directories remain clickable.
   - Missing local/runtime paths become plain literals instead of synthetic placeholders.

1. Fix the one remaining tracked repo-root relative link directly in place.

   - The final residual failure under
     `openspec/changes/cover-root-startup-in-compat-scan/specs/proof-lane-execution/spec.md`
     is a real relative-path bug, not a missing-target literal.
   - Repairing it keeps the full doc-link audit entirely green.

______________________________________________________________________

## Consequences

- Positive:

  - full documentation link audit returns to zero broken links
  - historical documents still retain their local/runtime path evidence as readable text

- Negative:

  - some historical path references stop being clickable because the repository does not track
    those targets
