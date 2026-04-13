# Design: Route collaboration runtime proofs

______________________________________________________________________

## Context

`collaboration-runtime` currently mixes several surface types:

- backend-neutral workflow entrypoints and skills;
- collaboration git policy profiles; and
- runtime package code and local coordination state.

Those surfaces do not need one monolithic proof.

The repository already has two useful proof leaves:

- `check_agent_backend_contract.py` for backend-neutral workflow guidance and skill interfaces; and
- `check_execution_boundary.py` for git/runtime guardrails tied to Docker-first and unattended
  safety semantics.

The missing piece is to route the right collaboration-runtime sub-surfaces to those existing leaves,
and to make the execution-boundary check inspect the tracked profiles that now embed universal-gate
commit routing.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- cover `skills/**` and related agent-neutral workflow surfaces with an explicit commit-stage proof;
- cover the shared-worktree-sensitive collaboration git profiles with an explicit commit-stage proof;
- reuse existing proof leaves instead of inventing parallel routing logic.

**Non-Goals:**

- add a new test-suite proof set for all control-plane runtime modules;
- normalize every agent profile to the same semantics; and
- claim that every `.config/tooling/agents/**` path is solved in one change.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - change-local proposal, design, tasks, and delta specs

- Repo-local extensions retained:

  - `system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml` as the governance-kernel routing snapshot
  - `check_agent_backend_contract.py` as the backend-neutral workflow proof leaf
  - `check_execution_boundary.py` as the runtime/git guardrail proof leaf

- Rejected parallel workflow:

  - creating a new one-off collaboration proof runner instead of extending the existing leaves and
    routing them through the kernel registry snapshot

______________________________________________________________________

## Decisions

- Add a dedicated `agent-backend-contract` proof set to the kernel registry snapshot and attach it to
  backend-neutral workflow entrypoints under `AGENTS.md`, `rules/agents/**`, and `skills/**`.
- Reuse `execution-boundary` for collaboration git profiles because those profiles now embed
  universal-gate pre-commit routing and shared-worktree safety keys.
- Extend `check_execution_boundary.py` only for the profiles with explicit shared-worktree or
  unattended alignment contracts: `git.toml`, `git.unattended.toml`, `profiles/interactive.toml`,
  and `profiles/unattended.toml`.
- Leave `supervised.toml`, `docs-governance-batch.toml`, `score.toml`, and team templates out of
  this change because the repo does not yet publish equally explicit behavioral contracts for them.

______________________________________________________________________

## Risks / Trade-offs

- Risk: some collaboration-runtime paths remain uncovered after this change.
  Mitigation: keep path scopes explicit and document the remaining gap rather than routing paths to
  an unrelated proof.
- Risk: `check_execution_boundary.py` could become an arbitrary config linter.
  Mitigation: limit new assertions to documented guardrails: universal-gate pre-commit routing,
  shared-worktree branch-switch protection, and unattended profile alignment.

______________________________________________________________________

## Migration Plan

- Add a scoped OpenSpec change.
- Extend `check_execution_boundary.py` with collaboration-profile contract assertions.
- Add `agent-backend-contract` and collaboration-profile routing to `system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml`.
- Add regression tests for the static check and governance routing.

______________________________________________________________________

## Open Questions

- Which proof surface should eventually own the remaining collaboration config files such as
  `score.toml`, `supervised.toml`, and `docs-governance-batch.toml`?
