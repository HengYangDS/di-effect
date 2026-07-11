# Design: Upgrade agentic OpenSpec runtime to 1.6.0

---

## Context

The Docker-first agentic OpenSpec service obtains its package version from a
Docker build argument supplied by the tracked tools environment. Both defaults
are stale at 1.4.1, and the repository checker validates topology but not the
specific release.

---

## Goals / Non-Goals

**Goals:**

- Make Docker, environment, operator guidance, and runtime readiness agree on
  official OpenSpec 1.6.0.
- Fail the runtime readiness check when either repository-owned supply surface
  declares another version.

**Non-Goals:**

- Replacing the official CLI with repository-local behavior.
- Altering compose topology, MCP transport, external services, or user-local
  environment files.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - the npm-distributed `@fission-ai/openspec@1.6.0` CLI and its standard
    `openspec --version` health check

- Repo-local extensions retained:

  - Docker/env supply declaration and the read-only agentic-toolchain contract

- Rejected parallel workflow:

  - a wrapper-specific OpenSpec version resolver; the container installs the
    official npm package directly

---

## Decisions

- Define one `REQUIRED_OPENSPEC_VERSION = "1.6.0"` contract constant in the
  runtime checker and derive required Docker/env tokens from it.
- Validate the tracked Docker default and environment assignment, not a live
  container image, so the contract is deterministic and runs without Docker.
- Route the requirement to `runtime-readiness`; it already owns Docker-first
  assumptions and readiness gating.

---

## Risks / Trade-offs

- [A future release requires a refresh] → a new change updates the one constant
  and the two supply declarations together.
- [Local environment overrides an example value] → the checker intentionally
  validates tracked source only and does not claim a local container has been
  rebuilt.

---

## Migration Plan

1. Add a failing checker test for the exact version and a stale env value.
2. Update the constant, Docker default, environment example, and README.
3. Run focused tests, the runtime checker, and strict official validation.
4. Revert the task branch commit to roll back without changing user-local env.

---

## Open Questions

None.
