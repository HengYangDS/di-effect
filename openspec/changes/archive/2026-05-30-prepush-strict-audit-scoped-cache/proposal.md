# Change: prepush-strict-audit-scoped-cache

## Why

Recent pre-push evidence shows a real full-policy timing residual:
`policy_full=227.69s > budget=150.00s`, with `quality.strict_audits` as the dominant slow step. The
residual is valid because the following clean push skipped the `policy_full` stage and therefore
cannot close the same-stage timing evidence.

The existing strict-audit cache already proves clean results by mode, runtime, config, and scoped
repo state, but only Vale has a scoped reuse path when HEAD changes. Markdownlint, mdformat, and
ruff fall back to full-scope execution even when their previous clean mode cache is still valid for
all unchanged files and only a small set of governed files changed.

## What Changes

In scope:

- Extend strict-audit scoped cache reuse across all cacheable modes:

  - `ruff` checks changed strict Python files.
  - `markdownlint` checks changed strict Markdown files.
  - `mdformat` checks changed strict Markdown files.
  - `vale` keeps the existing changed strict Markdown file path.

- Preserve the existing full-scope proof when cached runtime/config state is absent, dirty state is
  unsafe, or no scoped changed files can be proven.
- Add focused tests proving scoped reuse behavior and fallback posture.
- Add a proof-lane execution spec scenario so future hook optimization cannot become a hidden
  bypass.

Out of scope:

- Do not change pre-push timing budgets.
- Do not remove full-policy pre-push triggers.
- Do not add a new datastore, policy file, or optional dependency.

## Reuse Decision

- `reuse=extend`: extend the existing strict-audit cache and policy proof-lane implementation.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=pre-push-full-policy-timing; reuse=extend; change=strict audit
  full-policy checks may use mode-scoped cache reuse across ruff, markdownlint, mdformat, and Vale
  only when existing clean mode cache plus runtime/config state proves unchanged files remain
  covered; facet:surface=cli,schema; facet:lifecycle=validation
