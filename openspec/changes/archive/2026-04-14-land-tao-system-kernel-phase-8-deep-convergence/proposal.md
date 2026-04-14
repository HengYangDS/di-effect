# Proposal: BP-026 Phase 8 - Deep Convergence & Metadata Hardening

## Rationale
Following the initial topology reset (Phase 4), we still have "surface" packages (security, observability) and fragmented provider packages (cloud, db) that increase ontology entropy. This phase aims to:
1.  **Fold Capabilities into Core**: Integrate security and observability directly into the runtime kernel.
2.  **Consolidate Adapters**: Move external provider logic (AWS, Azure, Postgres, etc.) into the unified `di-effect-adapters` structure.
3.  **Hardening Metadata**: Achieve >95% metadata completeness by injecting missing YAML frontmatter.

## Scope
-   **Group A (Capability Fold)**: Fold `di-effect-security` and `di-effect-observability` into `di-effect-core`.
-   **Group B (Adapter Consolidation)**: Fold `di-effect-cloud` and `di-effect-db` into `di-effect-adapters`.
-   **Group C (Metadata Repair)**: Automated repair of documentation metadata across the repository.

## Capabilities & Impact
-   **Unified Runtime**: Core runtime handles security and observability natively without thin wrappers.
-   **Simplified Adapter Surface**: One package for all external integrations.
-   **Governance Score**: Projected increase of overall score to >95.

## Migration & Breaking Changes
-   Physical re-parenting of 4 packages.
-   Update imports for security, observability, cloud, and db.
-   Retire 4 package names from the repository ontology.
