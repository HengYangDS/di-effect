# Design: Normalize OpenSpec Archive Markdown

---

## Decision

`di-effect repo openspec official archive ...` should remain a passthrough to official OpenSpec
lifecycle semantics, but the repository wrapper may apply repo-local post-processing to newly
created archive Markdown before running repo-local guards.

The wrapper records the archive directory set before invoking the official CLI. After a successful
archive, it normalizes Markdown line breaks only for directories that were not present before the
official command ran.

---

## Rationale

This keeps authority boundaries clean:

- Official OpenSpec owns archive lifecycle, spec materialization, and state transition.
- The repository wrapper owns repo-local closeout hygiene such as Markdown line-break compliance and
  live-spec scope guards.
- Historical archive folders are not reflowed as collateral damage.

The change addresses the concrete CI failure class without asking agents to remember an extra manual
normalization step after every archive.

---

## Validation Strategy

Focused unit tests prove that a successful archive normalizes only new archive Markdown before the
live-spec guard runs. Existing wrapper tests keep passthrough behavior and guard ordering intact.

Repository validation covers OpenSpec delta scope, module layout, targeted tests, and changed-scope
policy.
