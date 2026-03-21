---
id: DEC-0008-openspec-only-sdd-toolchain
status: accepted
owner: architecture-committee
date: 2026-03-21
summary: Adopt OpenSpec as the only SDD toolchain and remove external drift adapters from active runtime.
supersedes: openspec/decisions/archive/0005-superseded-sdd-tooling-selection.md
links:
  change: openspec/changes/archive/2026-03/2026-03-20-spec-toolchain-probe-acceptance-bundle.md
  spec: openspec/specs/active/0001-open-spec-process.md
ssot_refs:
  - docs/ssot/guides/reference/12_SPEC_WORKFLOW.md
---

# OpenSpec-Only SDD Toolchain

## Summary

Adopt OpenSpec as the only SDD toolchain in this repository and remove external drift adapters from
the active runtime path.

---
## Context

The repository already runs on OpenSpec artifacts and OpenSpec CLI operations for day-to-day
spec lifecycle work. Running multiple SDD authoring systems in parallel adds ambiguity, duplicated
governance text, and avoidable operational overhead.

---
## Decision

1. OpenSpec is the only active SDD authoring tool in this repository.
1. Drift governance in active workflows uses repository-native checks and OpenSpec evidence.
1. MCP/IDE integration remains thin-bridge only: tool semantics come from upstream CLI behavior,
   not custom MCP semantics.

---
## Alternatives Considered

1. Keep multiple SDD authoring tools in active use: rejected due to governance ambiguity and
   duplicated maintenance burden.
1. Replace OpenSpec with another authoring tool: rejected due to migration cost and existing
   OpenSpec adoption across repo-local workflows.

---
## Consequences

1. Active docs, scripts, and MCP metadata must avoid deprecated authoring-tool references.
1. Probe and smoke evidence must validate OpenSpec contract only.
1. Historical records are retained under archive and must not be treated as active policy.

---
## Rollback Plan

1. Reopen this decision as draft and attach evidence showing OpenSpec-only path is insufficient.
1. Publish a new accepted decision with explicit migration and compatibility plan before any
   multi-tool reintroduction.

---
## Evidence

1. `docs/ssot/guides/reference/12_SPEC_WORKFLOW.md`
2. `scripts/run/run_spec_toolchain_probe.py`
3. `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py`
