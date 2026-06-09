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

| Finding class                 | Fact                                                                             | Disposition                                                                |
| ----------------------------- | -------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| Redirect mechanism            | `docs/_meta/redirects.toml` is consumed by registry sync and checks              | keep the mechanism; prune or retarget stale rows                           |
| Missing redirect targets      | stale rows pointed at old PIT/CDC, metrics, and retired study paths              | retarget PIT/CDC and metrics; delete retired study rows                    |
| Low-value historical template | `bp-018-weekly-run-mode-report-template.md` was archived and sealed              | delete; current non-cadence boundary remains in `bp-017` and `bp-021`      |
| Ecosystem archive fragments   | 13 small archived ecosystem-plan chapter fragments duplicated one packet context | merge into `eco-027-ecosystem-fragment-ledger.md` and redirect paths       |
| IR archive fragments          | 2 small archived IR execution fragments duplicated one packet context            | merge into `ir-010-ir-execution-fragment-ledger.md` and redirect paths     |
| Reference archive nesting     | one reference archive record lived directly below an archive root                | move under `archive/control-plane/` and redirect the old path              |
| Docs layout authority         | docs layout, `_meta`, archive roots, and docs runtime artifacts need one owner   | declare them in `.config/tooling/repo/artifacts.toml` and gate by checks   |
| Registry orphan state         | registry orphan check found no unregistered Markdown files                       | no immediate action                                                        |
| Rebalance findings            | rebalance now reports 0 actionable findings and 43 justified exceptions          | keep owner-led disposition policy in `.config/tooling/docs/rebalance.toml` |

## Remaining Debt Classes

### Large Current Authority Documents

Several active authority documents exceed the current rebalance split threshold. The current
disposition policy classifies those as owner-retained unless a future owner-led change can preserve
heading anchors, decision traceability, and generated index behavior.

Primary examples:

1. `docs/decisions/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md`
1. `docs/guides/reference/runbook-registry.md`
1. `docs/operations/blueprint/bp-003-docos-design.md`
1. `docs/operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md`

### Archived Planning Packet Granularity

The ecosystem and IR execution archive micro-fragments were merged into fragment ledgers. Apply the
same pattern to other archive packet families only when a combined evidence file improves retrieval
without losing stable redirect identity.

### Generated Projection Size

Large files under `docs/_generated/` are excluded from actionable rebalance findings by policy.
Their size is handled through generator ownership, not hand edits. If a generated report becomes
unusable, change its generator, source grouping, or projection target.

## Redirect Rule

Redirects are compatibility metadata, not navigation authority. Keep a redirect only when it routes
an old path to an existing current or historical owner surface. Remove it when both the source
corpus and the target corpus are retired and the archive policy names git history as the recovery
mechanism.

## Next Legal Work

1. Owner-led split of large active authority documents only when the owner creates a narrower
   authority surface.
1. Owner-led archive packet merge for future small planning evidence files.
1. Generator-led projection split for generated reports that become unusable.
1. Periodic redirect hygiene that validates targets after every physical docs migration.
1. Policy review when adding a new docs top-level entry, `_meta` file, archive root, or docs runtime
   artifact class.
