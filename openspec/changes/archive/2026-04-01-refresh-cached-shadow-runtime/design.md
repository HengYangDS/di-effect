# Design: Refresh cached shadow runtime

______________________________________________________________________

## Context

The Docker-backed proof lane already supports explicit reusable shadow roots inside one hook batch, but the shared runtime still rematerializes too much state between invocations and repeatedly pays the cost of `docker compose exec` command assembly. The shared checkout is concurrently dirty, so the runtime must keep correctness anchored in repo-scoped state checks and deterministic fallback rather than relying on operator discipline.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- reduce repeated Docker shadow setup cost without changing observable proof-lane behavior
- keep shadow-root reuse safe by storing enough repo and Docker state to decide between refresh and full rematerialization
- centralize direct Docker exec command construction so hook/runtime call sites stop reimplementing container-targeted invocation logic

**Non-Goals:**

- introduce a new background cache manager or alternative runtime authority
- widen shadow-root reuse beyond repo-scoped, explicitly refreshed boundaries
- change official OpenSpec lifecycle semantics or split a new capability away from `proof-lane-execution`

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - the standard active change workflow under `openspec/changes/`
  - the existing live capability owner [`openspec/specs/proof-lane-execution/spec.md`](../../specs/proof-lane-execution/spec.md)

- Repo-local extensions retained:

  - `.githooks/*` entrypoints that decide when Docker-backed proof commands can reuse cached shadow roots
  - `scripts.run.run_docker_shadow_exec` plus repo-local cache/state artifacts under `var/tools/autonomous/cache`
  - package-owned helper code in `di_effect_tooling.repo` that builds Docker exec commands without creating a new external control plane

- Rejected parallel workflow:

  - a separate cache daemon or shadow-runtime service was rejected because it would add another mutable authority and coordination channel when repo-scoped state plus fallback already solve the correctness problem

______________________________________________________________________

## Decisions

- Resolve direct gate-container exec commands through one package-owned helper so Docker exec assembly, env forwarding, and container-id lookup stay consistent across hooks and scripts.
- Persist shadow state per source repo and shadow root, including HEAD and Docker alternates metadata, so refresh can prove whether cached content is still valid.
- Refresh only dirty worktree paths plus the minimal `.git` metadata contract needed for the next git-aware step; if any prerequisite is missing or mismatched, delete cached state and fall back to full materialization.
- Keep hook-owned cached shadow roots stable per repo and service, but require refresh before any later git-aware step that observes host mutations.

______________________________________________________________________

## Risks / Trade-offs

- Risk: stale cached metadata could leak an incorrect shadow snapshot.
  Mitigation: compare stored HEAD, dirty paths, container id, and alternates target before reuse; delete state and rematerialize on mismatch or refresh failure.
- Risk: stable cache roots can accumulate residue across runs.
  Mitigation: retain explicit cleanup for ephemeral roots, keep cached state keyed by repo/service, and clear state on fallback paths.
- Risk: direct `docker exec` may diverge from `docker compose exec` semantics.
  Mitigation: route command construction through one helper that preserves env forwarding and fall back to compose exec when container resolution is unavailable.

______________________________________________________________________

## Migration Plan

- add package-owned Docker exec helpers plus repo-local shadow state and transfer helpers
- wire `run_docker_shadow_exec` and the affected hooks to use cached shadow roots with refresh/fallback behavior
- validate with targeted pytest coverage, OpenSpec validation, and `run_policy --mode fast --changed-only`
- preserve full materialization as the fallback path until the cached-refresh contract is proven in normal gate usage

______________________________________________________________________

## Open Questions

- None at this stage; the remaining work is validation and integration rather than boundary discovery.
