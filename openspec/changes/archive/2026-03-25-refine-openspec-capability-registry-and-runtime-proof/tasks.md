# Tasks: Refine OpenSpec Capability Registry And Runtime Proof

______________________________________________________________________

## Status

- State: archived
- Progress: 16/16 completed
- Last Updated: 2026-03-26
- Historical Note: This archive entry was normalized from a legacy flat proposal note; original task and design artifacts were not preserved in the source layout.

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Finalize proposal scope, stronger capability boundaries, and out-of-scope limits.
- [x] 0.2 Finalize delta spec coverage for the new and modified capabilities.
- [x] 0.3 Finalize design decisions on registry shape, orthogonal decision axes, and runtime proof reuse.

______________________________________________________________________

## Implementation

- [x] 1.1 Add the machine-readable capability registry plus loader and validation helpers for decision axes, boundary distinctions, and reciprocal adjacency.
- [x] 1.2 Update taxonomy projections and routing signals to use the richer registry, orthogonal facet model, and rendered boundary distinctions.
- [x] 1.3 Introduce `agent-surface-contracts` and remove overlapping backend-neutral and neutral-default requirements from neighboring capabilities.
- [x] 1.4 Extend the full-chain drill and MCP runtime probe so retained proof includes an actual `openspec` MCP tool invocation plus official schema/template proof and runtime contract evidence.
- [x] 1.5 Update OpenSpec docs, MCP guidance, and shared skill guidance to match the refined model and fuller official-surface reuse.
- [x] 1.6 Add a tracked archived-history normalization policy for legacy capability, `via=`, and facet metadata without rewriting archived proposals.
- [x] 1.7 Extend routing-signal evidence with explicit historical normalization classes, invalid historical facet handling, and topology-health review signals.

______________________________________________________________________

## Validation

- [x] 2.1 Add or update unit tests for the registry, facet policy, taxonomy, routing, and full-chain drill.
- [x] 2.2 Run targeted OpenSpec, lint, type, and test validation for the changed surfaces.

______________________________________________________________________

## Historical Record Preservation

- [x] Preserve the archived proposal artifact as the primary historical record.
- [x] Retain canonical archive metadata in `.openspec.yaml`.
- [x] Keep the canonical archive folder as the only active source of truth for this archived change.
- [x] Record that missing historical design or delta artifacts were unavailable in the source material when the archive was normalized.
