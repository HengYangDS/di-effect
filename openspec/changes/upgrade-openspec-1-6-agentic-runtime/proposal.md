# Proposal: Upgrade agentic OpenSpec runtime to 1.6.0

---

## Why

The Docker-first agentic runtime and tracked environment template still declare
OpenSpec 1.4.1. That stale supply version omits current 1.6 behavior and the
runtime checker verifies only token presence, allowing an older package to
persist silently.

---

## What Changes

In scope:

- Pin the Docker default and tracked environment example to `1.6.0`.
- Make the runtime readiness checker reject a Docker or environment OpenSpec
  pin other than `1.6.0`.
- Add focused tests and current operator guidance for the exact runtime pin.

Out of scope:

- Changing Docker Compose topology, MCP transport, or external runtime policy.
- Modifying archived OpenSpec changes, historical evidence, or primary-worktree
  user edits.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=agentic-openspec-runtime-supply; reuse=extend;
  change=Docker and tracked environment supply must use the verified official
  OpenSpec 1.6.0 release; facet:lifecycle=runtime,validation;
  facet:surface=cli,docs; facet:authority=official;
  facet:execution=container; facet:consumer=agent

---

## Impact

- `tools/agentic/Dockerfile`
- `.config/env/tools/.env.tools.example`
- `tools/agentic/README.md`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/agentic_toolchain.py`
- focused runtime readiness tests
