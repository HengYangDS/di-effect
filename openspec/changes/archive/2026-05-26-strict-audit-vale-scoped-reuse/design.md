# Design

## Boundary

The problem is not Vale itself and not the timing budget. The problem is proof granularity: a cached
full Vale success proves every unchanged file. If the runtime inputs are equivalent and only a small
set of scoped Markdown files changed, rechecking the whole repository repeats proven work.

The minimal safe rule is:

- require an existing clean `strict-audits:vale` cache entry;
- require the strict-audit runtime fingerprint to match;
- require a clean worktree before deriving changed files only from Git heads;
- run Vale on the changed Markdown files inside `QUALITY_STRICT_VALE_SCOPE`;
- update the normal cache entry only after scoped Vale succeeds.

## Why Only Vale

The observed residual is Vale-dominated: strict Vale took `66.81s` of a `71.58s` strict-audit step.
Markdownlint and mdformat were much smaller in the same run. Ruff has wider semantic coupling and no
current timing evidence forcing a scoped-reuse change here.

## Safety

The scoped path is disabled when:

- cache is disabled;
- baseline refresh is requested;
- no previous Vale cache entry exists;
- the cached and current runtime fingerprints differ;
- the worktree is dirty;
- no changed Markdown files are found in the configured Vale scope.

All other cases fall back to the existing full Vale audit.

## Expected Effect

For a governance/doc change that follows a previous clean full audit, the next pre-push full policy
should replace a full strict Vale scan with a small changed-file Vale run, then refresh the normal
cache entry for the current head. Hot cache behavior remains unchanged.
