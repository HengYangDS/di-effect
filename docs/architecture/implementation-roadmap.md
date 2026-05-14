---
Status: stable
Date: 2026-05-14
---

# Implementation Roadmap Boundary

- **Last Updated**: 2026-05-14
- **Status**: Active
- **Reference map**: [Architecture](README.md)

Architecture no longer owns delivery phase plans. This file exists to define that boundary and keep
old "implementation roadmap" references from being read as current implementation truth.

## Current Rule

Use these surfaces instead of architecture phase documents:

| Need                                           | Canonical surface                                                                                         |
| ---------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| Live behavior change                           | [OpenSpec changes](../../openspec/changes/README.md) and [OpenSpec specs](../../openspec/specs/README.md) |
| Durable architecture boundary                  | [ADR Index](../adr/adr-index.md)                                                                          |
| Tooling or process decision                    | [DEC Index](../dec/dec-index.md)                                                                          |
| Execution plan or historical planning evidence | [Planning Index](../planning/README.md)                                                                   |
| Implemented module truth                       | Package source and package README                                                                         |
| Release status                                 | [Release Operations](../operations/release/README.md) and [CHANGELOG](../operations/release/CHANGELOG.md) |

## Removed From Active Architecture

The previous roadmap tree mixed historical plans, stale implementation listings, optimization notes,
and plugin guides into the active architecture namespace. That structure made outdated plans look
normative and created broken diagram and link maintenance work.

Do not recreate:

- `docs/architecture/implementation-roadmap/`
- phase-numbered delivery files
- roadmap files that duplicate package source, OpenSpec specs, ADRs, DECs, or planning records
- long pseudo-implementation listings under architecture

## Allowed Future Use

This path may hold only a boundary summary like this one, or a future architecture-owned planning
overview after the authority chain is clear. Any future roadmap-like content must:

- name the governing OpenSpec change, ADR, or DEC;
- point to concrete package or planning evidence;
- avoid phase gates as active behavior claims;
- stay top-level under `docs/architecture`;
- pass the focused docs and governance checks before closeout.

For current work, start at [OpenSpec change guidance](../../openspec/changes/README.md).
