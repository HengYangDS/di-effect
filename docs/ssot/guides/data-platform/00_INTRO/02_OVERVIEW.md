# Data Platform - Overview

- **Last Updated**: 2026-03-01
- **Scope**: di-effect-core extensions (data platform DSL + orchestration adapters)
- **Status**: Active
- **Maturity**: Draft (design-ready)
- **Reference map**: This document

> **Thesis**: A policy-first data platform DSL built on a stable DI-Effect kernel, with adapters
> that enable broad integration.
>
> **SSOT**:
>
> - ADR-034 defines PipelineSpec/StepSpec and metadata schema.
> - ADR-035 defines adapter contracts and parity rules.
> - This guide mirrors those decisions for human readers.
>
> **App-layer minimization SSOT**:
>
> - guides/usage/03_ENTERPRISE_POSITIONING.md (Section 9, patterns).
> - guides/usage/01_CODE_EXAMPLES.md (Section 11, examples).
>
> **Metadata keys**:
>
> - SSOT: `di_effect_data/pkgdata/policy/registry.toml` (policy registry).
> - Policy DSL - Metadata Keys in
>   [Policy DSL - Metadata Keys](../90_APPENDIX/02_POLICY_DSL_METADATA_KEYS.md)
>   is the documentation mirror.
> - CI enforces policy registry lint in strict mode; runtime warns and preserves unknown keys.
> - Governance-sensitive deployments should include `audit.sink` and `ownership.team`
>   (`ownership.contact` recommended).
> - Enable the governance validation profile; otherwise default to base.
>
> **Execution protocol**:
>
> - Spec/Plan/Runner architecture and 00_04 coverage live in
>   [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md).

- **Index**: [Data Platform Guide](../README.md)
- **Back**: [Data Platform Guide](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)

---

## Section Index

This document is split into focused sections:

- [Contents](02_OVERVIEW/01_CONTENTS.md)
- [Goals and Non-Goals](02_OVERVIEW/02_GOALS_AND_NON_GOALS.md)
- [Reader Paths - Fast Track](02_OVERVIEW/03_READER_PATHS_FAST_TRACK.md)
- [Terminology Alignment](02_OVERVIEW/04_TERMINOLOGY_ALIGNMENT.md)
- [Runtime Semantics Alignment](02_OVERVIEW/05_RUNTIME_SEMANTICS_ALIGNMENT.md)
- [First Principles](02_OVERVIEW/06_FIRST_PRINCIPLES.md)
- [Dao -> Fa -> Shu -> Yong Map](02_OVERVIEW/07_DAO_FA_SHU_YONG_MAP.md)
- [Foundations and Constraints](02_OVERVIEW/08_FOUNDATIONS_AND_CONSTRAINTS.md)
- [Optimal Balance - Under Constraints](02_OVERVIEW/09_OPTIMAL_BALANCE_UNDER_CONSTRAINTS.md)
- [Integration Strategy](02_OVERVIEW/10_INTEGRATION_STRATEGY.md)
- [Data Platform Positioning](02_OVERVIEW/11_DATA_PLATFORM_POSITIONING.md)
- [Cross-Scenario Convergence (Dao -> Fa -> Shu ->
  Yong)](02_OVERVIEW/12_CROSS_SCENARIO_CONVERGENCE_DAO_FA_SHU_YONG.md)
- [Unified Substrate (Shared Contracts)](02_OVERVIEW/13_UNIFIED_SUBSTRATE_SHARED_CONTRACTS.md)
- [Ultimate Form - End-State Architecture](02_OVERVIEW/14_ULTIMATE_FORM_END_STATE_ARCHITECTURE.md)
- [Evolution Path - From Data Platform to Multi-Scenario
  Fabric](02_OVERVIEW/15_EVOLUTION_PATH_FROM_DATA_PLATFORM_TO_MULTI_SCENARIO_FABRIC.md)
- [Execution Roadmap - Quant Platform (Batch First, PIT
  Required)](02_OVERVIEW/16_EXECUTION_ROADMAP_QUANT_PLATFORM_BATCH_FIRST_PIT_REQUIRED.md)
- [BI and Consumption](02_OVERVIEW/17_BI_AND_CONSUMPTION.md)
- [Capability Coverage (Minimum)](02_OVERVIEW/18_CAPABILITY_COVERAGE_MINIMUM.md)
- [Capability Map (Full)](02_OVERVIEW/19_CAPABILITY_MAP_FULL.md)
- [Platform Architecture - Overview](02_OVERVIEW/20_PLATFORM_ARCHITECTURE_OVERVIEW.md)
- [Architecture Overview](02_OVERVIEW/21_ARCHITECTURE_OVERVIEW.md)
- [Extensibility Contract](02_OVERVIEW/22_EXTENSIBILITY_CONTRACT.md)
- [Resolved Questions - Logic](02_OVERVIEW/23_RESOLVED_QUESTIONS_LOGIC.md)

For cross-links and navigation, use the section index above.
