# Documentation Debt Ledger

- **Status**: Active
- **Last Updated**: 2026-06-09
- **Reference map**:
  [Documentation Operating Model](../guides/reference/documentation-operating-model.md)

## Purpose

Record docs lifecycle debt as facts, dispositions, and owner routes. This ledger is not a new
document type or lifecycle state. It is the operations account for cleanup decisions that should not
be rediscovered in every docs pass.

## Current Cleanup Batch

| Finding class                 | Fact                                                                               | Disposition                                                           |
| ----------------------------- | ---------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Redirect mechanism            | `docs/_meta/redirects.toml` is consumed by registry sync and checks                | keep the mechanism; prune or retarget stale rows                      |
| Missing redirect targets      | stale rows pointed at old PIT/CDC, metrics, and retired study paths                | retarget PIT/CDC and metrics; delete retired study rows               |
| Low-value historical template | `bp-018-weekly-run-mode-report-template.md` was archived and sealed                | delete; current non-cadence boundary remains in `bp-017` and `bp-021` |
| Ecosystem archive fragments   | 13 small archived ecosystem-plan chapter fragments duplicated one packet context   | merge into `eco-027-ecosystem-fragment-ledger.md` and redirect paths  |
| Registry orphan state         | registry orphan check found no unregistered Markdown files                         | no immediate action                                                   |
| Rebalance findings            | 60 structural findings remain across generated, decision, guide, and archive zones | defer to owner-led split, merge, or generated-projection work         |

## Remaining Debt Classes

### Large Current Authority Documents

Several active authority documents exceed the current rebalance split threshold. They should not be
split during cleanup-only work. Split them only when the owner can preserve heading anchors,
decision traceability, and generated index behavior.

Primary examples:

1. `docs/decisions/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md`
1. `docs/guides/reference/runbook-registry.md`
1. `docs/operations/blueprint/bp-003-docos-design.md`
1. `docs/operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md`

### Archived Planning Packet Granularity

The ecosystem archive micro-fragments were merged into one fragment ledger. Apply the same pattern
to other archive packet families only when a combined evidence file improves retrieval without
losing stable redirect identity.

### Generated Projection Size

Large files under `docs/_generated/` should be fixed through generator ownership, not hand edits. If
a generated report is too large, change its generator, source grouping, or projection target.

## Redirect Rule

Redirects are compatibility metadata, not navigation authority. Keep a redirect only when it routes
an old path to an existing current or historical owner surface. Remove it when both the source
corpus and the target corpus are retired and the archive policy names git history as the recovery
mechanism.

## Next Legal Work

1. Owner-led split of large active authority documents.
1. Owner-led archive packet merge for remaining small planning evidence files.
1. Generator-led projection split for large generated reports.
1. Periodic redirect hygiene that validates targets after every physical docs migration.
