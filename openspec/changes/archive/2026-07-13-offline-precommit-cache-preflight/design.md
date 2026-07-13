# Design: Offline Pre-Commit Cache Preflight

---

## Context

`di-effect ci pipeline` composes the canonical local proof stages. Its pre-commit stage delegates to
the package-owned direct pre-commit runtime, which normally lets pre-commit resolve missing remote
repositories by fetching them. Offline execution needs a deterministic admission check before that
delegation starts.

---

## Goals / Non-Goals

**Goals:**

- Make missing remote hook cache entries visible before any hook executes.
- Preserve ordinary online behavior.
- Keep the preflight read-only and package-owned.

**Non-Goals:**

- Reimplement pre-commit, mirror hook repositories, or bypass hook installation.
- Change the default fast-lane configuration or publish any remote state.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Official change creation, validation, and archive lifecycle.

- Repo-local extensions retained:

  - The local CI pipeline owns the opt-in command behavior and the repository OpenSpec gates bind
    the delta to its live proof-lane capability.

- Rejected parallel workflow:

  - A wrapper around pre-commit or a cached-hook bypass would create a second execution path and
    could falsely report a full proof lane as complete.

---

## Decisions

- The existing `proof-lane-execution` capability remains the single owner because the invariant is
  how a local proof lane admits and executes a pre-commit stage; no new capability is needed.
- The preflight reads the native pre-commit SQLite cache index in read-only mode and checks the base
  repository/revision entry plus any dependency-specific entries that pre-commit would clone.
- A missing entry emits a JSON payload with state `offline_precommit_cache_missing`, returns a
  nonzero result, and prevents selected stages from running.
- After a successful preflight, offline mode sets `GIT_ALLOW_PROTOCOL=file` for child stages. This
  preserves local Git operations while rejecting accidental remote Git protocol use.

---

## Risks / Trade-offs

- A repository cache entry alone does not claim that every language-specific hook environment is
  installed. The preflight deliberately proves source-cache admission only and does not fabricate a
  stronger full-CI claim.
- Pre-commit internals store dependency-specific cache rows. Checking both base and hook dependency
  rows prevents a subsequent cache miss from reaching a fetch path.

---

## Migration Plan

- Add focused unit tests for missing and complete cache states.
- Add the opt-in pipeline flag and preflight implementation.
- Validate focused tests, command help, repository OpenSpec gates, and the local closeout path.
- Roll back by removing the new opt-in flag and its preflight owner changes; no cache or remote
  state
  migration is required.

---

## Open Questions

- None. Language-specific hook environment health remains an existing pre-commit responsibility and
  is intentionally outside this cache-source admission change.
