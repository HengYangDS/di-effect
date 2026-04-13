# Design: Harden Repo-Local MCP Portability

______________________________________________________________________

## Context

The repo-local MCP sync flow builds `.ai/mcp/mcp.json` by rendering the shared MCP
profile, adapting it for the `repo-local-ai` target, and writing the result as JSON.
That gives the local file a runnable payload, but it also means the tracked projection
inherits repo-root absolute paths and live values from direct MCP env keys such as
`GITHUB_PERSONAL_ACCESS_TOKEN`.

The repository cannot replace those values with `<REPO_ROOT>`-style sample strings.
The repo-local smoke/runtime helpers execute with the repository root as `cwd` and expand
environment placeholders, but they do not interpret angle-bracket sample markers as a
runtime path contract. The projection therefore needs a portable form that is still
directly runnable.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Make `.ai/mcp/mcp.json` commit-safe under the cross-platform gate.
- Preserve repo-local runtime behavior by using repo-relative path tokens instead of
  non-runnable sample markers.
- Limit the normalization scope to the repo-local sync path.
- Prove the behavior with focused regression tests.

**Non-Goals:**

- Change user-home MCP install outputs for AI Assistant or Junie.
- Move target adaptation logic out of the tracked `local-client` rule family again.
- Introduce a repo-wide generic secret-redaction layer beyond this tracked projection.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec status --change <slug> --json`
  - `openspec validate`

- Repo-local extensions retained:

  - `scripts/sync/sync_local_mcp_config.py`
  - the repo-local tracked consumer file `.ai/mcp/mcp.json`
  - the MCP template/env contract helpers already owned by repo tooling

- Rejected parallel workflow:

  - Hand-editing `.ai/mcp/mcp.json` or relaxing cross-platform checks was rejected
    because the local file remains a consumer projection and must not become a second
    source of truth.

______________________________________________________________________

## Decisions

- Decision: Apply portability normalization only inside the repo-local sync flow.
  Rationale: the change is specific to the tracked `.ai/mcp/mcp.json` projection and
  should not silently change user-home install behavior.
- Decision: Rewrite only repo-owned absolute paths into repo-relative tokens.
  Rationale: values under the repo root are the cross-platform problem surface, while
  truly external absolute paths must not be guessed or rewritten incorrectly.
- Decision: Source secret-safe env replacements from tracked example/template values.
  Rationale: using `load_repo_example_template_env_values` plus the MCP template contract
  keeps the repo-local projection aligned with existing placeholder SSOT instead of adding
  one-off redaction literals.
- Decision: Keep post-target normalization order.
  Rationale: repo-local portability must preserve the already adapted local-client server
  set and must not reintroduce semantic memory or removed servers.

______________________________________________________________________

## Risks / Trade-offs

- Risk: repo-relative tokens depend on repo-root execution.
  Mitigation: the repo-local smoke/runtime path already executes from the repository root,
  and regression tests lock the normalization behavior.
- Risk: example-value sourcing could drift from tracked env SSOT.
  Mitigation: replacements come from existing template/env helpers rather than duplicated
  literals inside the sync script.
- Risk: future callers may want the same normalization behavior elsewhere.
  Mitigation: keep the helper boundaries explicit so a later change can extract shared
  runtime helpers only if another tracked surface needs them.

______________________________________________________________________

## Migration Plan

- Add repo-local portability helpers to `scripts.sync.sync_local_mcp_config`.
- Re-render `.ai/mcp/mcp.json` through the new flow.
- Validate targeted tests plus full policy.
- Archive the change once the committed baseline is accepted.

______________________________________________________________________

## Open Questions

- None for this scope.
