# Proposal: Align YouTrack smoke diagnostics

---

## Why

The repo-local YouTrack MCP bridge already allows trusted local HTTP endpoints by passing
`--allow-http`, but the smoke diagnostic layer does not translate that failure mode into a
human-facing hint. When `mcp-remote` rejects a non-local plain HTTP endpoint, operators only see raw
stderr and have to infer whether the issue is endpoint trust, hostname choice, or stale local
configuration.

This change keeps the behavior narrow: it improves smoke-readiness diagnostics for that specific
YouTrack failure path and aligns the local README with the existing canonical `.env.tools.local` and
`DI_EFFECT_YOUTRACK_PORT=8080` contract.

---

## What Changes

In scope:

- add a YouTrack-specific smoke hint for the `mcp-remote` non-HTTPS rejection case
- cover the new hint with a focused unit test and align local canonical port examples to `8080`
- update [`tools/youtrack/README.md`](../../../../tools/README.md) to reference
  `.config/env/tools/.env.tools.local`, the generated `--allow-http` bridge behavior, and the
  canonical `8080` local port

Out of scope:

- change generated MCP transport args or local bridge policy
- refactor unrelated smoke timeout, tool-call, or subprocess behavior
- migrate unrelated YouTrack runtime docs, tests, or provider flows

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=MCP smoke MUST surface actionable YouTrack guidance when `mcp-remote`
  rejects a non-local plain HTTP endpoint; facet:lifecycle=validation; facet:surface=cli,docs;
  facet:execution=host,container; facet:consumer=agent,hybrid; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/smoke_diagnostics.py
    ```

  - `tests/unit/di_effect_tooling/test_mcp_smoke.py`
  - `tools/youtrack/README.md`
  - `openspec/specs/runtime-readiness/spec.md`

- Interfaces, migrations, or operational risks:

  - no transport or auth behavior changes are introduced; only error guidance and docs change
  - the new hint depends on one upstream stderr string, so a focused unit test is required to catch
    future drift in `mcp-remote` wording
