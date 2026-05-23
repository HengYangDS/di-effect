# Design

## Decision

Strict-audit cache fingerprints use content tokens for repository-owned files and stat tokens only
for external tool executables.

## Rationale

The cache already resolves to the primary checkout so task worktrees and the primary checkout share
one cache file. Absolute path and mtime tokens contradicted that design because identical content in
different worktrees produced different fingerprints. Repo-relative content tokens preserve the real
invalidator: governed file content.

External tools stay stat-tokened because they are outside the repository and represent the active
host environment rather than tracked source truth.

## Boundaries

- Cache IO remains in `di_effect_tooling.docs.quality.strict.cache`.
- Strict audit execution remains in the strict-audits CLI.
- This change does not alter strict-audit scope, tool commands, or baseline refresh semantics.
