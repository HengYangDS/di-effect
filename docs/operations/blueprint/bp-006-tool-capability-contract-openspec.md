---
Status: stable
Date: 2026-04-14
---

# Tool Capability Contract (OpenSpec)

- **Status**: Active
- **Last Updated**: 2026-03-21

## Purpose

This document defines the sole capability boundary, invocation paths, and acceptance criteria for
OpenSpec in this repository.

---

## Scope and Role

1. OpenSpec is the only Spec-Driven Development (SDD) toolchain entrypoint.
1. Specification governance depends on the OpenSpec CLI plus repository-local spec checks.
1. No external drift adapter remains on the active execution path.

---

## Invocation Paths

1. CLI primary entrypoint: `openspec` or `npx @fission-ai/openspec`.
1. Repository probe entrypoint: `di-effect repo openspec check toolchain-probe`.
1. MCP entrypoint: the `openspec` server exposes `openspec`, `spec_bridge_status`, and
   `spec_toolchain_probe`.

---

## Forbidden Modes

1. Do not reintroduce non-OpenSpec SDD execution steps on the active path.
1. Do not depend on ad hoc or private external spec-adapter scripts in critical gates.

---

## Acceptance Criteria

1. The repository toolchain probe contains only OpenSpec plus the repository spec-delta gate and
   emits `status=pass`.
1. `check_agentic_toolchain_runtime` passes, and the runtime image / compose surfaces no longer
   include the removed external drift-adapter service.
1. MCP smoke testing against `openspec` can discover and invoke OpenSpec-related tools.

---

## Evidence Commands

```bash
di-effect repo openspec check toolchain-probe --report-json var/artifacts/openspec/spec_toolchain_probe.live.json --continue-on-failure
di-effect repo check runtime agentic-toolchain
di-effect repo openspec check container-mcp-smoke --service openspec
```
