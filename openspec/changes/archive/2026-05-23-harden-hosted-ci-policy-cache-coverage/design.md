# Design: Harden Hosted CI Policy Cache Coverage

---

## Context

The full-cached policy profile already composes cache-enabled steps, but hosted CI did not persist
the cache surfaces those steps use. Remote GitLab policy traces therefore reported a hot-profile run
as effectively cold at the runner boundary.

The local `var/cache` tree is not a suitable cache unit: it can include gigabytes of interpreter,
pytest, Hypothesis, Ruff, mypy, pip, uv, and other tool/runtime state. The cache boundary needs to
follow ownership rather than directory convenience.

---

## Goals / Non-Goals

**Goals:**

- Treat hosted CI cache declarations as part of the policy proof contract.
- Persist only repo-owned, lightweight, fingerprint-backed cache surfaces.
- Keep GitHub and GitLab hosted policy cache coverage aligned.
- Prevent first-run GitLab cache uploads from producing avoidable missing-path warnings.

**Non-Goals:**

- Do not cache all of `var/cache`.
- Do not treat third-party runtime directories as repo-owned policy state.
- Do not introduce new cache schemas or a second policy-cache framework.

---

## Decisions

- Hosted policy lanes persist the repo-owned cache roots `var/cache/docs`, `var/cache/quality`, and
  `var/cache/repo`.
- Hosted policy lanes persist singleton repo-owned cache files for CLI metadata, CLI governance,
  module layout, plugin schema, strict audits, BOM, markdownlint, and artifact-path marker checks.
- GitLab bootstrap creates the persisted cache roots and initializes singleton files with the
  existing `{"version": N, "entries": {}}` fingerprint-cache payload shape before cache upload.
- GitHub initializes the same cache roots and singleton files after cache restore so the post-job
  cache save has stable paths even on first runs.
- Hosted cache declarations explicitly exclude heavyweight or volatile directories such as
  `var/cache/mypy`, `var/cache/ruff`, `var/cache/pytest_cache`, `var/cache/hypothesis`,
  `var/cache/pycache`, `var/cache/grimp`, `var/cache/import-linter`, and changed-scope
  materialization under `var/cache/policy/scoped_targets`.

---

## Risks / Trade-offs

- Cache archives become larger than the previous sparse CLI-only cache. The added surfaces are
  bounded to lightweight JSON files and repo-owned cache roots.
- Placeholder singleton cache files must use the correct current cache version. Focused tests pin
  the versions so schema drift is visible during CI template edits.
- Some third-party tool caches remain cold in hosted CI. This is deliberate until those owners have
  bounded size and invalidation contracts.

---

## Migration Plan

- Update hosted template sources and regenerate tracked GitHub/GitLab projections.
- Add focused YAML-based tests for required and forbidden hosted policy cache paths.
- Validate OpenSpec, template sync, focused CI bootstrap tests, and changed-scope policy.

---

## Open Questions

- None.
