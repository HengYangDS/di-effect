# Design: Align YouTrack smoke diagnostics

______________________________________________________________________

## Context

The repo-local YouTrack stack is intentionally local-first and currently generates a shared
`mcp-remote` bridge with `--allow-http` so trusted Docker-local hostnames can reach the repo-owned
HTTP runtime. The smoke diagnostic parser already translates a few YouTrack stderr signatures into
actionable hints, but it leaves the non-HTTPS rejection path as raw stderr even though that path is
common during local Docker or host bridging.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- add one explicit smoke diagnostic for the non-HTTPS rejection path
- keep local README guidance aligned with the canonical env and bridge contract
- preserve current transport generation and runtime behavior

**Non-Goals:**

- redesign YouTrack MCP transport policy
- broaden the change into timeout, CI, or provider-runtime refactors
- introduce a second capability owner for the same readiness behavior

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change align-youtrack-smoke-diagnostics`
  - `runtime-readiness` as the single live capability owner for smoke-readiness behavior

- Repo-local extensions retained:

  - `check_openspec_change_completeness` still enforces complete change artifacts
  - `tools/youtrack/README.md` remains the repo-local operator guide that mirrors the tracked local
    runtime contract

- Rejected parallel workflow:

  - do not split this into a separate docs-only or MCP-governance change because the behavioral
    delta is smoke-readiness diagnosis, and the README update is only a supporting explanation

______________________________________________________________________

## Decisions

- Route the full change only to `runtime-readiness` because the primary invariant is actionable
  runtime-readiness feedback, not transport ownership.
- Add one dedicated stderr matcher for the `mcp-remote` non-HTTPS rejection string and keep the
  parser otherwise unchanged.
- Align local examples and notes to the canonical `DI_EFFECT_YOUTRACK_PORT=8080` contract so the
  docs and smoke fixtures no longer imply `8081` is the preferred local port.

______________________________________________________________________

## Risks / Trade-offs

- Upstream `mcp-remote` wording can drift: mitigate with a focused unit test that locks the expected
  string and hint content.
- README duplication can drift from generated config: mitigate by limiting the doc update to stable
  repo-local facts already declared in tracked env/config surfaces.

______________________________________________________________________

## Migration Plan

- update the smoke diagnostic parser and the narrow unit tests in the task worktree
- validate the targeted smoke unit suite and OpenSpec completeness/validation gates
- if the upstream rejection string changes later, adjust the parser and test together without
  changing transport policy

______________________________________________________________________

## Open Questions

- None at this scope.
