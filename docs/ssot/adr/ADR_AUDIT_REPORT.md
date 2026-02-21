# ADR: Audit Report - di-effect-core End State

- **Status**: Active
- **Last Updated**: 2026-02-09
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

## Executive Intent

This report rebuilds the ADR audit from first principles to deliver a logically tight, consistent, and optimal design for di-effect-core. It enforces SSOT, MECE, DRY, Single Responsibility, Rule of Three, and Zero-Overhead per `rules/guidelines.md`. It optimizes for testability, minimal app code, readability, maintainability, flexibility, extensibility, observability, and enterprise integration readiness under Python 3.6-3.13 constraints and modern Python/data stack integration needs. ADR_INDEX now marks ADR-001 to ADR-035 as Accepted (ADR-019 superseded), so this audit focuses on post-acceptance consistency across core docs, guides, and the ecosystem plan. The analysis focuses on di-effect-core as the target runtime; legacy implementation details are used only for capability mapping and migration context. Pipeline/orchestration contracts remain extension-only. All content is English-only.

______________________________________________________________________

## First-Principles Frame

1. DI builds object graphs deterministically from explicit contracts.
1. Effect makes side effects explicit, composable, and testable.
1. Identity and lifecycle semantics are explicit, stable, and audit-friendly.
1. The core stays minimal; extensions carry optional breadth.
1. The default path is observable, testable, and simple for application developers.
1. Performance claims require measurement; zero-overhead in hot paths is a gate, not a wish.
1. Specifications and adapter exports are deterministic and preserve core semantics.

______________________________________________________________________

## Hard Constraints and Optimization Objectives

Hard constraints:

1. Python 3.6-3.13 support with compat modules and a stable dependency policy.
1. Five-layer runtime is the only core engine; no additional runtime layers or facades.
1. Core depends on compat; core does not depend on di-effect-stdlib or extensions; no core re-exports.
1. Deterministic behavior with explicit error boundaries and lifecycle.
1. ADRs are English-only and SSOT is explicit.
1. Core exposes Result and Effect as the only FP abstractions; Computation is a policy wrapper; FP adapters live in extensions.
1. Testability is mandatory: deterministic behavior, no hidden global state, isolated unit tests without extensions.

**Continued**:
8\. Minimal app-facing surface is mandatory: default usage uses Registry/Injector/Result with no facade.
9\. Application-layer minimization patterns are mandatory: explicit registration, typed config boundaries, and minimal bootstrap (see enterprise positioning guide).
10\. Readability, maintainability, and extensibility are non-negotiable; no god objects or deep inheritance (guidelines).
11\. Dependency policy is curated, not zero-dependency: prefer mature packages when they reduce risk, keep core dependencies explicit and minimal.
12\. Policy registry format is TOML SSOT; Markdown Appendix A is the mirror; JSON exports are derived; YAML is config-only (ADR-034).

Optimization objectives (ranked):

1. Correctness and determinism.
1. Testability and observability.
1. Minimal app-facing surface.
1. Readability and maintainability.
1. Flexibility and extensibility.
1. Performance (profiled).
1. Integration readiness via extensions.

______________________________________________________________________

## Decision Precedence

Resolve conflicts in this order:

1. `rules/guidelines.md`
1. ADR SSOTs in `docs/ssot/adr/`
1. Policy registry (`di_effect_data/policy/registry.toml`) for metadata keys (SSOT); Appendix A in `guides/data-platform/90_APPENDIX.md` is the documentation mirror; optional machine-readable exports are derived from the policy registry.
1. `pyproject.toml` for dependency ranges and extras; `tox.ini` for the Python support matrix.
1. [planning/00/01_ECOSYSTEM_PLAN.md](../planning/00/01_ECOSYSTEM_PLAN.md)
1. Core docs in `docs/ssot/core/`
1. Guides in `docs/ssot/guides/`

Guides are human-facing mirrors; the data-platform guide set (`guides/data-platform/README.md`, `00_INTRO/02_OVERVIEW.md`, `01_DSL.md`, `03_ADAPTERS.md`, `90_APPENDIX.md`) is the intended source for pipeline DSL and orchestration usage and mirrors ADR-034/ADR-035. If a consolidated `DATA_PLATFORM_DSL_AND_ORCHESTRATION.md` is introduced later, it must be derived from this set and must not introduce new semantics. The policy registry (`di_effect_data/policy/registry.toml`) is the key-level SSOT for metadata keys; Appendix A in `guides/data-platform/90_APPENDIX.md` is the generated documentation mirror and must not be edited by hand. ADR-034/ADR-035 own schema, precedence, and validation mode. Application-layer minimization patterns are documented in `guides/usage/03_ENTERPRISE_POSITIONING.md` (Section 9) and `guides/usage/01_CODE_EXAMPLES.md`; they are operational guidance aligned to ADRs. Machine-readable exports are optional and derived from the policy registry.

______________________________________________________________________

## Optimization Model

Objective: maximize long-term enterprise value under strict constraints: correctness, explicit boundaries, testability, minimal app surface, readability, maintainability, flexibility, extensibility, Python 3.6-3.13 compatibility, minimal core dependencies. Integration readiness across mainstream Python and data/infra stacks is achieved via adapters, not core coupling. The optimum is the smallest core that preserves semantic rigor and performance while enabling unlimited growth through extensions.

Success means a stable core that is complete within its semantic boundary, with minimal surface area, a minimal app-facing workflow, and an extension system that scales without architectural drift.

### Balance Rules - Trade-off Ladder

| Tension                             | Balance rule                                                                                       | Outcome                          |
| ----------------------------------- | -------------------------------------------------------------------------------------------------- | -------------------------------- |
| Minimal core vs integration breadth | Keep contracts in core; integrations in extensions                                                 | Core stays small and stable      |
| Completeness vs minimalism          | Keep core complete within its semantic boundary; breadth stays in extensions                       | No core gaps or dependency bloat |
| Performance vs clarity              | Optimize only after profiling; keep hot paths lean                                                 | Zero-overhead fast path          |
| Type safety vs dynamic composition  | Explicit DepKey wrappers; allow type shorthand at API boundaries; no implicit type/name conversion | Predictable behavior             |
| Compatibility vs innovation         | Compat package for stable imports; extensions for new features                                     | Safe evolution                   |
| Observability vs overhead           | Hooks in core; exporters in extensions                                                             | Observability without core bloat |
| Reuse vs reinvention                | Prefer mature packages; avoid bespoke core frameworks                                              | Lower risk and higher quality    |
| Governance vs velocity              | Encode governance in metadata + CI profiles; runtime warns and preserves unknown keys              | Compliance without blocking      |

______________________________________________________________________

## Non-Goals

- Do not add runtime layers beyond the five-layer core.
- Do not force heavy integrations into core dependencies.
- Do not rewrite final design docs; align them to ADR SSOT.
- Do not add metaphor-first wrappers that introduce new runtime semantics in core.
- Do not add a proprietary pipeline DSL parser or orchestrator runtime into core.
- Do not preserve a Field facade in core; absorb capabilities directly.
- Do not conflate core DI DSL (`di.py`) with pipeline DSL (extension-only).
- Do not treat zero-dependency as a design goal; prefer curated mature packages where they reduce risk.

**Continued**:

- Do not add IO/State/Reader/Writer monads or typeclass machinery to core; keep FP adapters in extensions.

______________________________________________________________________

## Scope and Inputs

- Scope: di-effect-core ADRs (ADR-001 to ADR-033) plus extension boundary ADRs (ADR-034 to ADR-035) for pipeline/orchestration alignment with core and guides.

- Inputs (local):

  - `docs/ssot/adr/ADR-001` through `ADR-035`
  - [ADR_INDEX.md](ADR_INDEX.md)
  - [ADR_DEPENDENCY_MAP.md](ADR_DEPENDENCY_MAP.md)
  - `docs/ssot/core/*`
  - `docs/ssot/guides/*` (including `docs/ssot/guides/data-platform/*`)
  - Appendix A in `guides/data-platform/90_APPENDIX.md` (documentation mirror generated from the policy registry)
  - `guides/data-platform/README.md`, `00_INTRO/02_OVERVIEW.md`, `01_DSL.md`, `03_ADAPTERS.md` (intended human-facing DSL/orchestration source)
  - `guides/usage/03_ENTERPRISE_POSITIONING.md` (app-layer minimization patterns)
  - `guides/usage/01_CODE_EXAMPLES.md` (minimal app workflow exemplars)
  - [planning/00/01_ECOSYSTEM_PLAN.md](../planning/00/01_ECOSYSTEM_PLAN.md)

- Historical references (external, non-SSOT):

  - Legacy Field implementation (capability mapping context)
  - Field design analysis notes (legacy)
  - Historical dependency capability analysis
  - Historical dependency integration ADRs
  - ADR round-1 decision notes
  - ADR snapshot (2026-01-26)

______________________________________________________________________

## Method Overview

1. Define non-negotiable invariants.
1. Partition concerns into MECE axes.
1. Assign a single SSOT ADR per concept and detect overlaps.
1. Align with the ecosystem plan and core/guides.
1. Map Field implementation capabilities to core vs extension vs reject.
1. Review archived ADRs and dependency analyses for gaps or contradictions.
1. Enforce proof obligations and quality gates.

______________________________________________________________________

## Analysis Trace - Evidence Walkthrough

1. Apply `guidelines.md` as the top-level constraint system (SSOT/MECE/DRY, minimal core, Rule of Three).
1. Cross-check all ADRs for SSOT ownership and overlap, then validate against core docs and the ecosystem plan.
1. Inspect Field implementation modules (`core.py`, `observe.py`, `scope.py`, `path.py`, `cache.py`, `safe.py`, `fluid.py`, `free.py`) to classify capabilities into core, extensions, or reject.
1. Validate data-platform DSL/orchestration guides (README.md, 00_INTRO/02_OVERVIEW.md, 01_DSL.md, 03_ADAPTERS.md, 90_APPENDIX.md) against ADR-034/ADR-035 and policy registry SSOT.
1. Review archived ADRs and dependency capability analyses for missing or conflicting decisions; adopt only those consistent with current boundaries.

______________________________________________________________________

## Archive ADR Delta Analysis (Historical Inputs)

Historical ADR documents are non-SSOT and include pre-final assumptions. Only items that strengthen current boundaries or fill gaps are adopted.

| Archive signal                                                                                                              | Current ADR coverage                                             | Decision / Action                                                                                                                                                               |
| --------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dependency capability reuse (attrs, pyrsistent, immutables, lazy-object-proxy, wrapt/makefun, pluggy, networkx, cachetools) | ADR-001, ADR-006, ADR-027, ADR-018, ADR-029, ADR-016 + core docs | Retain as implementation guidance; keep compat boundary and optional extras; no new ADR required.                                                                               |
| Immutables hot-path optimization (Registry/Cache)                                                                           | ADR-029 + core docs (map backend)                                | Treat immutables as an optional MapBackend for hot paths; keep pyrsistent default for portability; gate by performance evidence.                                                |
| makefun + hypothesis "mandatory"                                                                                            | ADR-006, ADR-020, ADR-025 + test docs                            | makefun remains core dependency when constructor injection requires signature preservation; hypothesis remains test-only but required in di-effect-test; no runtime dependency. |
| Deep observability integration (structlog/OTel in core)                                                                     | ADR-011, ADR-015                                                 | Keep exporters and SDKs in extensions; core emits data-only hooks only.                                                                                                         |
| Retry/resilience in core (tenacity)                                                                                         | ADR-020, ADR-025                                                 | Keep resilience helpers in extensions or stdlib; do not add to core runtime.                                                                                                    |
| Property-based laws (hypothesis)                                                                                            | Guidelines + CI gates                                            | Keep as test requirement in di-effect-test; no runtime dependency in core.                                                                                                      |
| Early rejection of five-layer architecture                                                                                  | ADR-002                                                          | Superseded by accepted five-layer core; no change.                                                                                                                              |
| Toolz/funcy FP utilities as core requirements                                                                               | ADR-020, ADR-025                                                 | Keep optional or stdlib-level; core stays minimal.                                                                                                                              |
| Legacy assumption: no compatibility or breaking-change cost                                                                 | ADR-020, ADR-032                                                 | Superseded; compatibility boundaries and migration policy are now required.                                                                                                     |
| Legacy simplification (Result + Computation only)                                                                           | ADR-003, ADR-023                                                 | Superseded; Effect remains core; FP adapters stay in extensions.                                                                                                                |

### Archive Delta Rationale Appendix

Rationale highlights for each historical signal:

- Dependency capability reuse: Adopted as implementation guidance only. The behavior is already governed by ADR-020 (reuse policy), ADR-029 (MapBackend), ADR-006 (constructor injection signature integrity), and ADR-027 (hooks). No new ADR needed.
- Immutables hot-path optimization: Adopted as an optional MapBackend for hot paths; pyrsistent remains the default for portability. Promotion to default requires performance evidence.
- makefun + hypothesis: makefun is retained where constructor injection requires signature preservation; hypothesis is required in di-effect-test but remains test-only (no runtime dependency).
- Observability in core: Rejected for core; keep as extension-only per ADR-011/ADR-015 to avoid core bloat and preserve data-only diagnostics.
- Retry/resilience in core: Rejected for core; belongs in extensions or stdlib to keep Injector semantics deterministic (ADR-020/ADR-025).
- Property-based law testing: Adopted in tests (di-effect-test) to enforce Result/Effect laws; not a runtime dependency (guidelines + CI gates).
- Five-layer architecture rejection: Superseded by ADR-002; core stays five-layer as the sole runtime engine.
- Toolz/funcy as core requirements: Not required for core; remain optional or stdlib-level (ADR-020/ADR-025).
- No compatibility cost assumption: Superseded by ADR-032 and migration policy; breaking changes require explicit guidance.
- Result+Computation only: Superseded by ADR-003/ADR-023; Effect remains core; FP adapters in extensions.

______________________________________________________________________

## Core Invariants - Non-Negotiables

1. **Single runtime engine**: five-layer architecture remains the only runtime engine.
1. **Explicit error boundaries**: Result is the business failure channel; framework failures are exceptions.
1. **Immutable core structures**: deterministic behavior, safe concurrency, stable cache keys.
1. **Thread safety is explicit**: ThreadSafeInjector is opt-in with bounded overhead; default Injector remains single-threaded.
1. **Concurrency is explicit**: no implicit sync parallelism; async resolution is explicit and isolated.
1. **Extensibility via hooks**: core emits hooks; extensions implement exporters and integrations.
1. **Minimal core dependencies**: no heavy optional runtime dependencies in core; optional features remain lazy; zero-dependency is not a requirement when mature packages reduce risk.

**Continued**:
8\. **Reuse-first**: prefer mature packages listed in `pyproject.toml`; avoid bespoke core frameworks.
9\. **Keying consistency**: identity for dependencies must be deterministic and collision-safe.
10\. **Scope correctness**: lifecycle semantics must be explicit and audit-friendly.
11\. **Testability**: core behavior must be deterministic, observable, and easy to test in isolation.
12\. **Application simplicity**: the default usage path must be minimal and intuitive for app developers.
13\. **Readability and maintainability**: designs must be easy to understand, change, and audit.
14\. **Flexibility and extensibility**: core stays small while enabling unlimited growth via extensions.

**Continued**:
15\. **Integration readiness**: core contracts enable adapters to mature Python and data frameworks.
16\. **Performance and rigor**: algebraic laws are explicit and testable; no hidden overhead in hot paths.
17\. **Compatibility**: Python 3.6-3.13 support with stable backports and predictable dependency policy.
18\. **No orchestration runtime in core**: pipeline DSL and orchestration adapters remain extensions and compile to core constructs.
19\. **Deterministic compilation**: the same inputs produce the same plan and graph outputs.
20\. **Pipeline graph separation**: pipeline edges are not DI dependencies; adapters preserve both graphs distinctly.
21\. **No duplicate runtime surfaces**: facades that duplicate core semantics are not part of core.

**Continued**:
22\. **Deterministic adapter exports**: orchestration adapters export stable identifiers and ordering with parity tests against local Injector runs.
23\. **Policy clarity**: metadata schema and validation are extension-owned (ADR-034/ADR-035); the policy registry (`di_effect_data/policy/registry.toml`) is the key-level SSOT; Appendix A in `guides/data-platform/90_APPENDIX.md` is the documentation mirror. Registry format is TOML SSOT; JSON exports are derived; YAML is config-only. Optional machine-readable exports are derived from the policy registry. Precedence and conflict rules are explicit; CI validates strictly; runtime warns and preserves unknown keys.
24\. **Observability data-only**: core returns structured payloads and emits hooks; no printing or side effects in core diagnostics.
25\. **No extra FP runtime**: core exposes Result and Effect as the only FP abstractions; IO/State/Reader/Writer live in extensions; no HKT or typeclass machinery in core.
26\. **Curated dependencies, not zero-dependency**: reuse mature packages when they reduce risk; keep dependencies explicit and minimal, but do not sacrifice correctness for zero-dep purity.
27\. **App-layer minimization**: explicit registration packs, typed config boundaries, and minimal bootstrap patterns are mandatory and must remain extension-free by default.
28\. **Design clarity**: new contributors should understand core flow in under 30 minutes; changes must be localized and reviewable.

______________________________________________________________________

## MECE Axes

1. **Semantics**: Result algebra, error channel policy, operators.
1. **Architecture**: five-layer model, core types, contracts.
1. **Concurrency and execution model**: async vs sync, parallelism, thread-safety.
1. **Identity and Graph**: dependency keys, graph export, cycle rules.
1. **Lifecycle**: scope model, cache behavior, cleanup protocols.
1. **Compatibility and dependency policy**: backports, backends, curated dependencies, optional extras, Python version range.
1. **Observability**: hooks taxonomy, payload contracts, extension boundaries.

**Continued**:
8\. **Ecosystem boundary**: core vs di-effect-stdlib vs compat vs extensions.
9\. **Quality and usability**: testability contract and minimal app-facing surface.
10\. **Evolvability**: readability, maintainability, flexibility, extensibility constraints.
11\. **Integration and policy governance**: adapter contracts, metadata governance/validation, optional dependencies, ecosystem alignment, DSL and orchestration boundaries.
12\. **Functional boundary**: Result/Effect in core, FP adapters in extensions only.

______________________________________________________________________

## MECE and Overlap Diagnostics

| Area                                 | Overlap or gap                      | Resolution                                                                                                                                                                                                                                                                    |
| ------------------------------------ | ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Error boundaries                     | ADR-007 vs ADR-028 vs ADR-023       | ADR-028 owns error boundary rules; ADR-007 defines exception taxonomy; ADR-023 defines Result algebra.                                                                                                                                                                        |
| Run/resolve return semantics         | ADR-004 vs ADR-028 vs ADR-023       | ADR-004 owns Injector.run/resolve return types; ADR-028 owns error boundary rules; ADR-023 owns Result algebra.                                                                                                                                                               |
| Observability                        | ADR-011 vs ADR-027 vs ADR-015       | ADR-027 is SSOT for hook names and payloads; ADR-011 defines strategy; ADR-015 remains extension-only.                                                                                                                                                                        |
| Diagnostics vs observability         | ADR-007 vs ADR-011 vs ADR-018       | ADR-007 defines error payloads; ADR-011 defines hooks; ADR-018 defines graph export payloads.                                                                                                                                                                                 |
| Cache and scope                      | ADR-016 vs ADR-005                  | ADR-005 owns scoped cache semantics and lifecycle; ADR-016 owns optional cross-injector cache only.                                                                                                                                                                           |
| Thread safety                        | ADR-012 vs ADR-005                  | ADR-012 owns thread-safe injector semantics; ADR-005 owns scope semantics.                                                                                                                                                                                                    |
| Parallelism                          | ADR-014 vs ADR-010                  | ADR-014 rejects sync parallelism; ADR-010 owns async concurrency.                                                                                                                                                                                                             |
| Graph export                         | ADR-018 vs ADR-019                  | ADR-019 remains superseded; ADR-018 is updated with DepKey metadata for round-trip fidelity.                                                                                                                                                                                  |
| Serialization vs graph export        | ADR-026 vs ADR-018                  | ADR-026 owns serialization formats/adapters; ADR-018 owns dependency graph export.                                                                                                                                                                                            |
| Field facade                         | Facade vs core contracts            | Facade removed; capabilities absorbed into core contracts (ADR-031).                                                                                                                                                                                                          |
| Operator laws                        | ADR-022 vs ADR-023                  | ADR-023 owns Result algebra; ADR-022 owns operator semantics and law checks.                                                                                                                                                                                                  |
| Functional abstractions              | ADR-003 vs ADR-017 vs FP extensions | ADR-003 defines Effect; ADR-017 rejects HKT/typeclass machinery; IO/State/Reader/Writer live in extensions.                                                                                                                                                                   |
| Compatibility and public import path | ADR-008/ADR-029 vs ADR-032          | ADR-032 defines the compat boundary and public import path; ADR-008/029 reference only; no core re-export.                                                                                                                                                                    |
| Optional integrations                | ADR-020 vs ADR-025                  | ADR-020 owns ecosystem layout; ADR-025 owns optional dependency policy and loading rules.                                                                                                                                                                                     |
| Dependency capability reuse          | Archives vs ADR-020/ADR-029/ADR-006 | ADR-020 defines reuse policy and boundaries; ADR-029 defines map backend fast path; ADR-006 covers constructor injection signatures. Archived recommendations do not override these ADRs.                                                                                     |
| Config boundary                      | ADR-021 vs pipeline metadata        | ADR-021 owns typed config adapters; ADR-034/ADR-035 own metadata schema and precedence; no custom parser.                                                                                                                                                                     |
| Metadata governance                  | Guide appendices vs ADR-034/ADR-035 | ADR-034 owns metadata schema; ADR-035 owns precedence/validation mode and parity; the policy registry is the key-level SSOT and Appendix A in `guides/data-platform/90_APPENDIX.md` is the mirror; optional machine-readable exports may be derived for tooling.              |
| Pipeline DSL and orchestration       | Guides vs ADR-034/ADR-035           | ADR-034 is SSOT for the pipeline spec; ADR-035 is SSOT for adapter contracts; the data-platform guide set is the intended human-facing source and must mirror ADRs (a consolidated `DATA_PLATFORM_DSL_AND_ORCHESTRATION.md`, if created, must be derived from the guide set). |
| DSL terminology                      | Core DI DSL vs pipeline DSL         | ADR-002 defines core DI DSL (`di.py`); ADR-034 defines pipeline DSL in extensions; avoid naming conflation.                                                                                                                                                                   |

______________________________________________________________________

## Merge, Split, and New ADR Assessment

| Candidate                                  | Issue                                      | Decision                 | Rationale                                                                                                                                                                                                                                           |
| ------------------------------------------ | ------------------------------------------ | ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-023 vs ADR-024                         | Core Result vs Result extensions           | Keep separate            | Keeps core minimal; extensions can evolve without core churn.                                                                                                                                                                                       |
| ADR-011 vs ADR-027                         | Strategy vs hook contract                  | Keep separate            | Different abstraction levels; prevent duplication by referencing ADR-027.                                                                                                                                                                           |
| ADR-018 vs ADR-019                         | Graph export vs visualization              | Keep ADR-019 superseded  | Visualization is history-only; export remains SSOT.                                                                                                                                                                                                 |
| ADR-020 breadth                            | Ecosystem layout vs enterprise positioning | Keep as single ADR       | Boundary rules are unified and referenced by ecosystem plan; no 3rd duplication yet.                                                                                                                                                                |
| ADR-034 vs ADR-035                         | DSL spec vs adapter contract               | Keep separate            | Spec vs mapping/runtime contract; MECE boundary.                                                                                                                                                                                                    |
| New ADR: dependency capability integration | Historical recommendations                 | No new ADR               | Fold into ADR-020/ADR-029/ADR-006/ADR-027 and core docs; keep observability/retry in extensions; dependency ranges remain SSOT in `pyproject.toml`.                                                                                                 |
| New ADR: metadata governance               | Possible gap                               | No new ADR               | ADR-034/ADR-035 already own schema, precedence, and validation mode; the policy registry is the key-level SSOT and Appendix A in `guides/data-platform/90_APPENDIX.md` is the mirror; optional machine-readable exports may be derived for tooling. |
| New ADR: app-layer minimization patterns   | Possible gap                               | No new ADR               | Patterns live in `guides/usage/03_ENTERPRISE_POSITIONING.md` (Section 9) and `guides/usage/01_CODE_EXAMPLES.md`; anchored to ADR-002/ADR-020.                                                                                                       |
| New ADR: Field compatibility layer         | Legacy concern                             | Extension-only if needed | Avoid core bloat; only add if real migration demand appears.                                                                                                                                                                                        |

______________________________________________________________________

## Proof Obligations and Quality Gates

Obligations:

- Every invariant maps to exactly one primary SSOT ADR; secondary references must point to it.
- No Accepted ADR depends on a Draft ADR.
- Any gap marked **Partially resolved** must list an explicit Acceptance Gate; the gap remains open until the gate passes in CI or documented evidence.
- Minimal app workflow requires no extension packages.
- App-layer minimization patterns in `guides/usage/03_ENTERPRISE_POSITIONING.md` and `guides/usage/01_CODE_EXAMPLES.md` must remain core-only and deterministic.
- Core does not depend on di-effect-stdlib or extensions; compat is the public import path; no core re-exports.
- Core API stays small and reviewable; no god objects or deep inheritance (per guidelines).
- Core behavior remains deterministic and testable without hidden global state.

**Continued**:

- Integrations are optional and lazy, with explicit error boundaries.
- Pipeline and adapter exports are deterministic, preserve metadata, and enforce precedence/conflict rules with parity tests against local runs.
- Metadata keys are stable and documented in the policy registry; Appendix A in `guides/data-platform/90_APPENDIX.md` is the mirror. Validation is strict in CI; runtime warns and preserves unknown keys.
- Validation profiles are enforced in CI; default profile is base, governance profile requires `audit.sink` and `ownership.team` (with `ownership.contact` recommended).
- Performance claims are backed by performance checks and law checks across Python 3.6-3.13.
- Core exposes Result and Effect as the only FP abstractions; no extra FP runtime types or typeclass machinery in core.
- Core emits data-only diagnostics; no printing or side effects in core error paths.

Quantified gates:

- Coverage: line >= 95% and branch >= 90% for core business logic.
- Complexity: CCN \<= 10 for core functions; no core class > 10 methods or > 500 LOC.
- Hot-path overhead: resolve \<= 20% over direct factory call.
- Thread-safe overhead: ThreadSafeInjector \<= 10% over Injector.
- Concurrency correctness: sync, thread-safe, and async factories resolve without deadlocks or duplicate singleton instantiation.
- Compatibility: all `tox.ini` Python versions pass with the compat package.
- Pipeline export: spec build/compile determinism and adapter export ordering meet ADR-034/ADR-035 targets.

______________________________________________________________________

## CI Verification Matrix

| Gate                                       | Signal                                                                                                                                                                | Tooling                                               |
| ------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| Laws                                       | Property tests for Result and Effect                                                                                                                                  | pytest + hypothesis                                   |
| Coverage                                   | Line >= 95%, branch >= 90%                                                                                                                                            | pytest-cov                                            |
| Performance                                | Hot path and thread-safe budgets                                                                                                                                      | performance checks                                    |
| Compatibility                              | Python 3.6-3.13 matrix                                                                                                                                                | tox                                                   |
| Concurrency correctness                    | ThreadSafeInjector and AsyncInjector resolve under contention without duplicate singleton creation                                                                    | pytest                                                |
| Boundary integrity                         | No core imports from di-effect-stdlib or extensions; no core re-exports                                                                                               | static import scan                                    |
| API boundaries                             | No Draft dependency in Accepted ADRs                                                                                                                                  | ADR audit script                                      |
| Superseded ADR references                  | No superseded ADRs referenced as SSOT without annotation                                                                                                              | [SSOT-05](../guides/reference/05_RUNBOOK_REGISTRY.md) |
| Functional boundary                        | No FP adapter modules or typeclass machinery in core                                                                                                                  | static import scan                                    |
| Data-only diagnostics                      | No print or logging side effects in core                                                                                                                              | static scan                                           |
| Metadata validation (extensions)           | Policy keys, schema, and profile requirements validated in CI (strict mode); policy registry is SSOT; Appendix A is the mirror; optional export validation if present | [SSOT-11](../guides/reference/05_RUNBOOK_REGISTRY.md) |
| Optional export generation (extensions)    | Machine-readable export derived from the policy registry for tooling (optional)                                                                                       | [SSOT-12](../guides/reference/05_RUNBOOK_REGISTRY.md) |
| Pipeline determinism (extensions)          | Spec build/compile determinism                                                                                                                                        | pytest                                                |
| Deterministic export ordering (extensions) | Stable export ordering and identifiers                                                                                                                                | pytest                                                |
| Adapter parity (extensions)                | Local Injector parity with orchestrator exports                                                                                                                       | pytest                                                |

______________________________________________________________________

## Gap Register

| Gap                                                         | Status   | Impact                                | Resolution                                                                                                                                                                                                                                                                       | Implementation Gate                                                                                                               |
| ----------------------------------------------------------- | -------- | ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| DepKey policy missing                                       | Resolved | Identity clarified                    | ADR-030 accepted                                                                                                                                                                                                                                                                 | N/A                                                                                                                               |
| Field capability absorption not defined                     | Resolved | Facade duplication removed            | ADR-031 updated to absorb capabilities; no facade                                                                                                                                                                                                                                | N/A                                                                                                                               |
| Compat boundary missing                                     | Resolved | Dependency sprawl                     | ADR-032 accepted; ADR-008/029 updated to reference compat boundary                                                                                                                                                                                                               | N/A                                                                                                                               |
| Compat re-export redundancy                                 | Resolved | Extra surface and confusion           | ADR-032/008/029/025 updated; compat is public, no core re-export                                                                                                                                                                                                                 | N/A                                                                                                                               |
| Dependency capability reuse unclear                         | Resolved | Reinvention or dependency sprawl      | ADR-020/ADR-029/ADR-006/ADR-027 + archive assimilation; curated dependencies allowed, zero-dependency not required                                                                                                                                                               | N/A                                                                                                                               |
| Cycle policy missing                                        | Resolved | Deterministic cycle handling          | ADR-033 accepted                                                                                                                                                                                                                                                                 | N/A                                                                                                                               |
| SESSION scope absent                                        | Resolved | Scope leaks                           | ADR-005 updated with Session semantics and clear_session                                                                                                                                                                                                                         | N/A                                                                                                                               |
| Scoped vs global cache unclear                              | Resolved | Incorrect caching                     | ADR-016 clarifies scoped cache vs optional GlobalCache                                                                                                                                                                                                                           | N/A                                                                                                                               |
| Graph export lacks key metadata                             | Resolved | Lossy exports                         | ADR-018 encodes DepKey metadata                                                                                                                                                                                                                                                  | N/A                                                                                                                               |
| Observability boundary unclear                              | Resolved | Core bloat                            | ADR-011/015 define core hooks vs exporters                                                                                                                                                                                                                                       | N/A                                                                                                                               |
| Testability and minimal workflow missing                    | Resolved | Hard to adopt                         | ADR-002/020 updated with minimal workflow constraint                                                                                                                                                                                                                             | N/A                                                                                                                               |
| Lifecycle protocol not explicit                             | Resolved | Leaks and nondeterministic cleanup    | ADR-005 clarifies cleanup hooks                                                                                                                                                                                                                                                  | N/A                                                                                                                               |
| Signature caching and reflection safety not explicit        | Resolved | Overhead and reflection risk          | ADR-006/013 require cached signatures and reflection guards                                                                                                                                                                                                                      | N/A                                                                                                                               |
| DI error diagnostics payload not explicit                   | Resolved | Debug friction                        | ADR-007/028 define structured payload fields                                                                                                                                                                                                                                     | N/A                                                                                                                               |
| Adapter contract coverage incomplete (orchestration parity) | Resolved | Adapter inconsistency                 | ADR-035 defines the orchestration adapter contract; ADR-034 defines the DSL spec; ADR-025 governs optional dependency loading                                                                                                                                                    | Implementation gate: parity tests (at least one orchestrator) + deterministic export ordering tests + policy registry lint passes |
| Observability dependency inflation                          | Resolved | Core bloat                            | ADR-015 updated; OTel API/SDK moved to extensions                                                                                                                                                                                                                                | N/A                                                                                                                               |
| Performance rigor not gated                                 | Resolved | Targets and gates defined             | ADR-013/022/023 include performance targets and acceptance checks                                                                                                                                                                                                                | N/A                                                                                                                               |
| Field metaphors and wrappers exceed SSOT                    | Resolved | Semantics consolidated                | Facade removed; core wrappers eliminated                                                                                                                                                                                                                                         | N/A                                                                                                                               |
| Pipeline DSL spec not anchored                              | Resolved | Adapter drift risk                    | ADR-034 accepted as spec SSOT                                                                                                                                                                                                                                                    | Implementation gate: determinism tests (spec build/compile) + policy registry lint passes                                         |
| Metadata policy keys not SSOT                               | Resolved | Policy drift and validation ambiguity | policy registry is the key-level SSOT; Appendix A in `guides/data-platform/90_APPENDIX.md` is the mirror; ADR-034/ADR-035 define validation profiles and strict vs warn mode; governance requires `audit.sink` and `ownership.team`; optional exports may be derived for tooling | N/A                                                                                                                               |
| Policy registry file not materialized                       | Resolved | SSOT ambiguity and tooling drift      | `di_effect_data/policy/registry.toml` created; Appendix A generated from the registry; policy registry lint and optional export validation enabled in CI                                                                                                                         | N/A                                                                                                                               |
| FP boundary unclear                                         | Resolved | Core bloat risk                       | ADR-003/017 plus Functional Abstraction Boundary in this report                                                                                                                                                                                                                  | N/A                                                                                                                               |

______________________________________________________________________

## SSOT Drift Scan (Core + Guides)

| Location                                            | Drift                                                                                | Impact           | Action                                                                                                                              |
| --------------------------------------------------- | ------------------------------------------------------------------------------------ | ---------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `core/03/05_TESTING.md` (Completeness checks table) | Resolved: ADR-018 now owns graph export + visualization; ADR-019 noted as superseded | SSOT clarity     | No action required                                                                                                                  |
| Consolidated DSL/orchestration doc                  | `DATA_PLATFORM_DSL_AND_ORCHESTRATION.md` is not present                              | Reader confusion | Treat the data-platform guide set as the intended human-facing source; if a consolidated doc is added, make it a derived index only |

______________________________________________________________________

## Design Corrections

1. Introduce a dependency identity SSOT to unify type-based DI and name-based string keys (ADR-030).
1. Absorb Field capabilities and remove facade/metaphor wrappers from core (ADR-031).
1. Clarify scope + lifecycle: SESSION/tenant_scope, clear_session, explicit init/cleanup hooks (ADR-005).
1. Enforce reflection safety and signature caching for constructors and compilation (ADR-006/013).
1. Define DI error payload shape and run/resolve boundaries (ADR-007/028/004).
1. Formalize dependency cycle rules and Lazy semantics for deterministic cycle handling (ADR-033).
1. Clarify concurrency and thread-safety boundaries: no sync parallelism; AsyncInjector explicit; ThreadSafeInjector opt-in (ADR-010/014/012).

**Continued**:
8\. Consolidate observability boundaries: hooks in core; exporters and OpenTelemetry in extensions (ADR-011/015/027).
9\. Preserve graph export fidelity with key metadata; keep serialization separate (ADR-018/026).
10\. Move compatibility foundations to `di-effect-compat` and make it the public import path; no core re-exports (ADR-032/008/029/025).
11\. Codify quality constraints: testability, minimal app surface, readability, maintainability, flexibility, performance rigor (ADR-020).
12\. Enforce FP boundary: Result/Effect only in core; IO/State/Reader/Writer in extensions (ADR-003/017).
13\. Anchor pipeline DSL + orchestration adapter contracts with deterministic export ordering, precedence rules, runtime context normalization, and parity tests (ADR-034/035).
14\. Establish the policy registry (`di_effect_data/policy/registry.toml`) as the metadata key SSOT with governance keys (`audit.sink`, `ownership.team`) and strict CI validation (ADR-034/ADR-035 + policy registry lint + optional exports); Appendix A mirrors the registry.
15\. Reaffirm curated dependency reuse and remove any zero-dependency expectation; keep optional dependencies lazy and extension-scoped (ADR-020/ADR-025/ADR-029).

______________________________________________________________________

## Field Metaphor Audit

Conclusion: metaphor-heavy wrappers are not necessary in core. They duplicate Registry/Graph/Injector semantics, violate SSOT and MECE, and raise cognitive and testability costs. Even under destructive changes, the optimal design is to remove the facade and absorb capabilities into core contracts directly. Any legacy naming can only exist outside core as an optional compatibility layer and is not required under the accepted breaking change.

### Field Capability Coverage Map

| Field module        | Capability                                             | Core mapping                                | Decision                                                |
| ------------------- | ------------------------------------------------------ | ------------------------------------------- | ------------------------------------------------------- |
| `field/core.py`     | Field/Particle identity, metadata, scope, entanglement | Registry + DepKey + Scope + DependencyGraph | Absorb in core (ADR-031/030/005/018)                    |
| `field/entangle.py` | Dependency edge helpers                                | DependencyGraph edge APIs                   | Absorb in core (ADR-018)                                |
| `field/observe.py`  | Resolution order, cycle detection, scoped cache        | Injector + Cycle Policy + ScopedCache       | Absorb in core (ADR-033/005)                            |
| `field/path.py`     | Path monoid and canonical names                        | NameKey + Path                              | Absorb in core (ADR-030)                                |
| `field/scope.py`    | Scope enum + request/session/tenant context            | ScopeManager + contextvars                  | Absorb in core (ADR-005)                                |
| `field/cache.py`    | HybridCache performance layer                          | di-effect-perf extension                    | Extension-only; optional and profiled (ADR-016)         |
| `field/safe.py`     | SafeField Result wrapper                               | di-effect-stdlib or di-effect-fp            | Extension-only; core uses Result directly (ADR-023/028) |
| `field/fluid.py`    | Operator DSL and fluent API                            | di-effect-fp or di-effect-data              | Extension-only; no new runtime semantics in core        |
| `field/free.py`     | Free monad                                             | di-effect-fp                                | Extension-only; not part of core FP boundary            |

Notes:

- Field metaphors are removed from core to reduce cognitive load and preserve SSOT.
- Any legacy naming or convenience helpers must live outside core and remain thin.

______________________________________________________________________

## Target End State - Final Design

### Identity and Keying

- **DepKey** = `TypeKey | NameKey` (explicit wrappers).
- **TypeKey**: wraps type for static typing and type-based DI.
- **NameKey**: wraps canonical string for name-based DI and graph export.
- **Path** resolves to NameKey with canonical dot-joined segments.
- **Alias rules**: cross-conversion only via explicit alias mapping.

### Scope and Cache

- Scopes: `SINGLETON`, `TRANSIENT`, `REQUEST`, `SESSION`.
- `tenant_scope` is an alias for session semantics.
- ScopeManager uses contextvars and exposes clear_session.
- Lifecycle protocol is explicit: optional `__post_init__` and `__pre_destroy__` or context manager hooks are invoked deterministically.
- ScopedCache is default; GlobalCache is optional and separate.
- HybridCache is optional, gated by profiling, in `di-effect-perf`.

### Field Capability Absorption - No Facade

- NameKey and Path provide string-based identity; no implicit conversion between type and name keys (type shorthand normalizes to TypeKey only).
- Registry supports named registrations and metadata; graph export fidelity is defined separately (see Graph Export).
- DependencyGraph exposes explicit edge operations; entangling is a graph concern, not a facade.
- Injector provides resolve and run; any convenience helpers remain thin functions.
- Any DSL is syntax-only and compiles to core constructs; no new runtime monad types in core.
- Metaphor-first wrappers are removed from core; no facade remains.
- Breaking change: legacy Field names are removed from core; no compatibility layer in core.

**Continued**:

- Affected ADRs: ADR-030 (DepKey/Path), ADR-005 (scopes), ADR-018 (graph export), ADR-016 (cache policy), ADR-031 (facade removal).

### Functional Abstraction Boundary

- Core exposes Result and Effect as the only FP abstractions.
- Computation is a policy wrapper over Effect, not an FP abstraction.
- IO/State/Reader/Writer live in extensions (di-effect-fp) and compile to Effect.
- No HKT or typeclass machinery in core; use explicit adapters.

### Concurrency and Thread Safety

- Sync Injector is single-threaded with no implicit parallelism.
- ThreadSafeInjector is opt-in and bounded by explicit overhead targets.
- AsyncInjector governs concurrency; sync core path remains deterministic.

### Compatibility Boundary

- `di-effect-compat` owns backports and backends.
- Core depends on compat directly; compat is the public import path.
- Public imports for backports live in `di_effect_compat.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo}` (importlib.metadata via `di_effect_compat.metadata`); backend selectors live in `di_effect_compat.map_backend`; core does not re-export them.
- Re-exports are only allowed as short-lived migration shims outside core (for example, extension compatibility layers) with explicit deprecation.
- di-effect-stdlib depends on compat and may depend on core types; core does not depend on stdlib.
- Avoid duplicate public surfaces: core must not re-export extension adapters, optional dependency shims, or pipeline DSL objects.

### Observability Boundary

- Core defines hook names and payload schema (ADR-027).
- Core emits hooks only; exporters are extension-only.
- Core diagnostics are data-only; no printing or logging side effects in core.
- Named registrations and graph operations use the same hook taxonomy (per ADR-027).
- OpenTelemetry API/SDK and plugins live in extensions; core has no tracing dependencies.

### Graph Export

- Graph export encodes DepKey type and canonical string.
- Mermaid and JSON exports include key metadata for round-trips.
- Graph export is diagnostic and deterministic; serialization is a separate concern.

### Testability and App Simplicity

- Default app workflow: register -> resolve or run -> Result or exception boundary.
- Deterministic behavior: no hidden global state; explicit boundaries only.
- Test doubles: registries, scopes, injectors allow easy substitution.
- Diagnostics are data-only; payload details follow ADR-007/028.
- App surface is minimal: Registry, Graph, Injector, and Result are sufficient; no facade is required.
- App-layer minimization patterns live in `guides/usage/03_ENTERPRISE_POSITIONING.md` (Section 9) and `guides/usage/01_CODE_EXAMPLES.md`; keep them extension-free by default.

### Readability, Maintainability, Extensibility

- Readability: core API stays small and consistent; each ADR owns one concept.
- Maintainability: SRP boundaries keep change localized.
- Flexibility: runtime policies are configurable without altering semantics.
- Extensibility: new features land in extensions with stable hooks and payloads.

### Integration and Performance

- Integration: core exposes stable adapter points; adapters live in extensions.
- Performance budgets are enforced via performance targets referenced by ADR-013/022/023; hot paths avoid abstraction overhead.
- Rigor: Result and Effect laws are validated and reviewed.

### Integration Topology - Extension Tiers

- This list is non-exhaustive; new extensions must follow adapter contracts and optional dependency rules.
- Dataframes: Pandas, Polars, PyArrow.
- Distributed compute: Dask, Ray.
- Orchestration: Dagster, Airflow, Prefect, DolphinScheduler.
- Pipeline DSL and orchestration adapters: di-effect-data, di-effect-orchestration.
- Storage and databases: MySQL, PostgreSQL, MSSQL, DolphinDB, DuckDB.
- Caching and messaging: Redis, Kafka, RabbitMQ.

**Continued**:

- ML and AI stacks: PyTorch.
- Data quality and schema: Great Expectations, Soda, Pandera, PyArrow.
- Lineage and catalog: OpenLineage, DataHub, OpenMetadata.
- Governance and policy: PII redaction, RBAC, audit controls.
- See [planning/00/01_ECOSYSTEM_PLAN.md](../planning/00/01_ECOSYSTEM_PLAN.md) for the full package panorama.

______________________________________________________________________

## Pipeline DSL and Orchestration Alignment - Extension-only

- The data-platform guide set (`guides/data-platform/README.md`, `00_INTRO/02_OVERVIEW.md`, `01_DSL.md`, `03_ADAPTERS.md`, `90_APPENDIX.md`) is the intended human-facing source for DSL and orchestration; it mirrors ADR-034/ADR-035. If a consolidated `DATA_PLATFORM_DSL_AND_ORCHESTRATION.md` is created, it must be derived from this set only.
- Pipeline DSL stays in extensions; core has no parser and no new runtime layers.
- PipelineSpec and StepSpec are immutable extension SSOTs (ADR-034) and compile to core Computation and Injector.
- Pipeline edges are distinct from DI dependencies; adapters preserve both graphs without conflation.
- Orchestration adapters map PipelineSpec deterministically and preserve local Injector parity.
- No implicit parallelism in the sync core path; concurrency is orchestrator-level or AsyncInjector-level.
- Trigger metadata (`trigger.*`) is adapter-mapped; event triggers require `trigger.source` and `trigger.event`; schedule vs event conflicts fail fast.
- Policy precedence is explicit: step overrides pipeline; limits resolve to lower bounds.

**Continued**:

- Policy namespaces (e.g., quality, lineage, governance, audit, ownership, partition, backfill, resource, sla, schema, catalog, obs, cache, trigger, source, sink, sql, ddb, lifecycle, release) are extension-owned and adapter-mapped.

- Metadata keys are dot-separated and lower-case; the policy registry (`di_effect_data/policy/registry.toml`) is the key-level SSOT (ADR-034/ADR-035); Appendix A in `guides/data-platform/90_APPENDIX.md` is the mirror. Validation is strict in CI; runtime warns and preserves unknown keys.

- Machine-readable exports (JSON) are optional and extension-owned; when present they are derived from the policy registry.

- Registry format choice: TOML is the policy registry SSOT (comments, stable diff, deterministic parsing via `tomllib`/`tomli`); Appendix A is the documentation mirror; JSON is an optional export for tooling; YAML remains config-only because typing/anchors and parser variance make it a poor schema SSOT. This is the simplest single-SSOT design that stays diff-friendly and reviewable.

- Audit metadata (`audit.sink`) and ownership fields (`ownership.team`, `ownership.contact`) are included in the policy registry and Appendix A mirror; adapters preserve them when present.

- Governance validation profile requires `audit.sink` and `ownership.team` in CI; runtime warns if missing and preserves unknown keys.

- `catalog.owner` is data product ownership; `ownership.team` is pipeline operational ownership; they may match but are not interchangeable.

- Runtime overrides are explicit and logged; adapter defaults apply only when metadata is missing.

- Runtime context is normalized (run_id, task_id, schedule_time, attempt, upstream_tasks) for traceability and parity tests.

- Event run keys are deterministic (event.id plus optional partition) to support dedup in adapters.

- Data passing defaults to materialized datasets; in-memory passing is local-only.

**Continued**:

- Extension packages must provide parity tests: local Injector run vs orchestrator export.
- Config remains external and typed; DSL stays code-as-config with no custom parser in core.

______________________________________________________________________

## Integration Architecture Pattern Set

Each adapter follows a standard contract and remains protocol-first and compositional (avoid deep inheritance and keep the surface small). The list below captures principles; the Adapter Template is the step-by-step checklist.

1. **Provider mapping**: external resources map to DepKey with explicit key type.
1. **Scope mapping**: adapter declares lifecycle expectations (singleton, request, session).
1. **Boundary mapping**: operational failures raise core exceptions; business failures use Result.
1. **Observability mapping**: adapter emits core hook payloads; exporters remain extensions.
1. **Dependency gating**: optional dependencies are lazy and version-checked at first use.
1. **Policy mapping**: precedence and conflict rules are deterministic; strict in CI; runtime warns and preserves unknown keys.
1. **Runtime context normalization**: standardize run_id, task_id, schedule_time, attempt, upstream_tasks.

**Continued**:
8\. **Deterministic export ordering**: stable ordering and identifiers; parity tests enforce equivalence.
9\. **Metadata governance**: policy registry is the key-level SSOT; Appendix A in `guides/data-platform/90_APPENDIX.md` is the mirror; validation runs in CI; optional exports are derived from the policy registry.

______________________________________________________________________

## Adapter Template - Canonical

Minimal adapter contract for extensions (operational checklist derived from the Integration Architecture Pattern Set):

1. Define adapter module with a single public factory.
1. Accept DepKey or explicit TypeKey or NameKey.
1. Validate optional dependency at first use.
1. Validate metadata against the policy registry (SSOT) with the selected profile; strict in CI; runtime warns and preserves unknown keys; default profile is base; governance profile requires `audit.sink` and `ownership.team`. Keep Appendix A aligned as the documentation mirror.
1. Normalize runtime context (run_id, task_id, schedule_time, attempt, upstream_tasks).
1. Derive deterministic event run keys from event.id plus optional partition for event-triggered exports.
1. Validate precedence and conflict rules; adapter defaults apply only when metadata is missing.

**Continued**:
8\. Map operational failures to core exceptions.
9\. Emit core hook payloads for observability.
10\. Preserve deterministic ordering and stable identifiers in exports.
11\. Provide parity tests for local execution vs adapter export.

______________________________________________________________________

## Minimal App Workflow and Anti-Patterns

Minimal workflow:

1. Define providers with explicit type hints.
1. Register dependencies or use the constructor decorator.
1. Run or resolve; handle Result (business errors) or framework exceptions at the boundary.

Anti-patterns:

- Implicit auto-registration in core.
- Mixing TypeKey and NameKey without explicit aliasing.
- Using optional integrations in core code paths.
- Relying on core re-exports for compat/backports instead of `di_effect_compat`.
- Re-exporting stdlib or extension APIs from core (boundary erosion).
- Catching exceptions inside core combinators.
- Metaphor-first wrappers that obscure core DI semantics.

______________________________________________________________________

## Constraint to ADR Traceability Matrix

Primary owner is listed first; secondary references follow when needed.

| Invariant                                      | SSOT ADR(s)                                                                                                                              |
| ---------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Single runtime engine                          | ADR-002                                                                                                                                  |
| Explicit error boundaries                      | ADR-028, ADR-023, ADR-004                                                                                                                |
| Immutable core structures                      | ADR-001, ADR-029                                                                                                                         |
| Thread safety is explicit                      | ADR-012                                                                                                                                  |
| Concurrency is explicit                        | ADR-010, ADR-014                                                                                                                         |
| Extensibility via hooks                        | ADR-027, ADR-011                                                                                                                         |
| Observability data-only                        | ADR-011                                                                                                                                  |
| Minimal core dependencies                      | ADR-020, ADR-032                                                                                                                         |
| Reuse-first                                    | ADR-020, ADR-025                                                                                                                         |
| Curated dependencies (no zero-dep)             | ADR-020, ADR-029, ADR-025                                                                                                                |
| Keying consistency                             | ADR-030                                                                                                                                  |
| Scope correctness                              | ADR-005                                                                                                                                  |
| Lifecycle cleanup                              | ADR-005 (update)                                                                                                                         |
| Testability                                    | ADR-020 (update)                                                                                                                         |
| Application simplicity                         | ADR-002 (update)                                                                                                                         |
| App-layer minimization                         | ADR-020 (update), ADR-002 (update)                                                                                                       |
| Readability and maintainability                | ADR-020 (update)                                                                                                                         |
| Flexibility and extensibility                  | ADR-020, ADR-027                                                                                                                         |
| Integration readiness                          | ADR-025, ADR-020 (update)                                                                                                                |
| Performance and rigor                          | ADR-022, ADR-023, ADR-013                                                                                                                |
| Diagnostics and debuggability                  | ADR-007 (update), ADR-018                                                                                                                |
| Compatibility and public import path           | ADR-032, ADR-008, ADR-029                                                                                                                |
| Orchestration boundary                         | ADR-020 (update)                                                                                                                         |
| Deterministic compilation                      | ADR-013                                                                                                                                  |
| Pipeline spec immutability and metadata schema | ADR-034                                                                                                                                  |
| Pipeline graph separation                      | ADR-034                                                                                                                                  |
| Deterministic adapter exports                  | ADR-035                                                                                                                                  |
| Policy precedence and conflict resolution      | ADR-035                                                                                                                                  |
| Metadata governance                            | ADR-034 (schema) + ADR-035 (validation/precedence) + policy registry (SSOT) + Appendix A mirror in `guides/data-platform/90_APPENDIX.md` |
| No duplicate runtime surfaces                  | ADR-031                                                                                                                                  |
| Functional abstraction boundary                | ADR-003, ADR-017                                                                                                                         |

______________________________________________________________________

## Optimization Mapping - Before to After

| ADR     | Current role                    | Required change                                                                                                                                                                                                                              |
| ------- | ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-002 | Five-layer architecture         | Add minimal app workflow and API surface constraints                                                                                                                                                                                         |
| ADR-003 | Effect standardization          | Clarify FP boundary: Result/Effect are FP abstractions; Computation is a policy wrapper                                                                                                                                                      |
| ADR-005 | Scope abstraction               | Add SESSION, tenant_scope alias, clear_session, lifecycle protocol, scoped cache policy                                                                                                                                                      |
| ADR-006 | Constructor injection           | Add reflection safety rules and signature caching                                                                                                                                                                                            |
| ADR-031 | Field capability absorption     | Remove facade; absorb capabilities into core contracts (breaking change)                                                                                                                                                                     |
| ADR-007 | Exceptions base                 | Add DI error payload rules (path, suggestions, cycle detail)                                                                                                                                                                                 |
| ADR-008 | Backports in core               | Move to compat boundary; remove core re-export requirement                                                                                                                                                                                   |
| ADR-009 | TypeVar registry                | Add TypeVars for DepKey, TypeKey, NameKey                                                                                                                                                                                                    |
| ADR-010 | Async processing                | Add sync vs async dependency rules                                                                                                                                                                                                           |
| ADR-011 | Observability                   | Enforce core-only hooks, exporter boundary                                                                                                                                                                                                   |
| ADR-013 | Progressive compilation         | Add cache policy and profiling gates for plan reuse                                                                                                                                                                                          |
| ADR-015 | OpenTelemetry                   | Move OTel API/SDK and plugin to extensions; core keeps hooks only                                                                                                                                                                            |
| ADR-016 | Global cache                    | Separate from scoped cache; HybridCache optional                                                                                                                                                                                             |
| ADR-017 | HKT simulation                  | Align FP boundary; reject typeclass machinery in core; keep FP adapters in extensions                                                                                                                                                        |
| ADR-018 | Graph export                    | Add NameKey and TypeKey metadata                                                                                                                                                                                                             |
| ADR-020 | Enterprise architecture         | Add compat split, extension index, dependency reuse policy (no zero-dep), pipeline DSL/orchestration packages, app-layer minimization patterns, testability and extensibility governance                                                     |
| ADR-021 | Config adapter and syntax sugar | Clarify external typed config and no custom parser; pipeline DSL uses code-as-config                                                                                                                                                         |
| ADR-025 | Optional dependencies           | Add adapter rules and performance gating                                                                                                                                                                                                     |
| ADR-029 | MapBackend strategy             | Move to compat ownership; avoid core re-export paths                                                                                                                                                                                         |
| ADR-032 | Compatibility base boundary     | Remove core re-export requirement; treat compat as public                                                                                                                                                                                    |
| ADR-034 | Pipeline DSL specification      | Add extension SSOT for PipelineSpec/StepSpec, metadata schema, validation mode, policy registry (metadata key SSOT; Appendix A mirror; optional JSON export), and registry format rationale (TOML SSOT; YAML config-only); align with guides |
| ADR-035 | Orchestration adapter contract  | Add extension SSOT for deterministic export ordering, policy precedence/conflict rules, runtime context normalization, and parity tests                                                                                                      |

______________________________________________________________________

## Post-029 ADRs - Current

| ADR                                              | Scope     | Decision focus                                                                                                                | Status   |
| ------------------------------------------------ | --------- | ----------------------------------------------------------------------------------------------------------------------------- | -------- |
| ADR-030: Dependency Key Policy                   | Core      | DepKey = TypeKey or NameKey, alias rules, Path normalization                                                                  | Accepted |
| ADR-031: Field Capability Absorption (No Facade) | Core      | Absorb Field capabilities into core contracts; remove facade; breaking change                                                 | Accepted |
| ADR-032: Compatibility Base Boundary             | Global    | `di-effect-compat` split; no core re-exports                                                                                  | Accepted |
| ADR-033: Dependency Cycle Policy                 | Core      | Cycle timing, Lazy[T] semantics, deterministic failure behavior                                                               | Accepted |
| ADR-034: Pipeline DSL Specification              | Extension | PipelineSpec/StepSpec, metadata schema, validation mode, graph separation, compile to core                                    | Accepted |
| ADR-035: Orchestration Adapter Contract          | Extension | Adapter mapping, policy precedence/conflict rules, runtime context normalization, parity tests, deterministic export ordering | Accepted |

All ADRs are authored in English and follow `ADR_TEMPLATE.md`.

______________________________________________________________________

## Final ADR Shape - Current

| Category         | ADRs                                    | Status                        |
| ---------------- | --------------------------------------- | ----------------------------- |
| Current SSOT set | ADR-001 to ADR-035 (ADR-019 superseded) | Accepted                      |
| Superseded       | ADR-019                                 | Superseded (kept for history) |

The current design is ADR-001 through ADR-035 with stable IDs and a reading order governed only by `ADR_INDEX.md`. Implementation gates for ADR-034/ADR-035 are listed in `ADR_DEPENDENCY_MAP.md` and enforced at implementation stage.

______________________________________________________________________

## ADR Ordering Plan

ADR IDs never change. Reading order remains the SSOT in `ADR_INDEX.md` and is aligned as follows:

1. ADR-030 (Dependency Key Policy) is placed before scope and graph concerns in L2.
1. ADR-031 (Field Capability Absorption) follows ADR-006 in L2.
1. ADR-033 (Dependency Cycle Policy) follows ADR-013 in L2.
1. ADR-032 (Compatibility Base Boundary) precedes ADR-008 in L5.
1. Place ADR-034 (Pipeline DSL Specification) after ADR-020 in L3 (accepted, extension-only).
1. Place ADR-035 (Orchestration Adapter Contract) after ADR-034 in L3 (accepted, extension-only).

______________________________________________________________________

## Future ADR Extension Guide

1. Confirm the concept is not already defined (SSOT check in ADRs and core docs).
1. Apply the Rule of Three; avoid abstraction before the third duplication.
1. Classify the change as **core** or **extension**; core changes must preserve the five-layer engine and Result/Effect boundary.
1. For extension DSLs or adapters, add extension-level ADRs and keep core unchanged; define metadata schema, validation mode, and parity tests.
1. Update the policy registry (SSOT) and regenerate Appendix A as the mirror; update optional JSON exports if present; document conflict rules and runtime context normalization.
1. Use `ADR_TEMPLATE.md` and capture constraints, boundaries, acceptance gates, and migration notes if breaking.
1. Ensure minimal app-facing surface and testability are explicitly preserved; document any added steps for application code.
1. Validate app-layer minimization patterns (Enterprise Positioning Section 9 + Code Examples) remain satisfied; update guides if needed.

**Continued**:
9\. Reference existing ADRs instead of duplicating semantics (MECE/DRY).
10\. Update `ADR_INDEX.md` and `ADR_DEPENDENCY_MAP.md` with reading order and dependencies.
11\. Keep ADRs English-only and scoped to core vs extension boundaries.

### ADR Seed Template - Minimal

Use this minimal seed to keep new ADRs consistent and enforce rollback discipline:

```text
Title:
Scope: Core | Extension
Type: New | Update | Deprecation
Problem:
Decision:
Constraints:
Non-goals:
SSOT owner and references:
Compatibility impact:
App-layer impact:
Migration + rollback plan:
Acceptance gates (performance checks):
```

Trigger checklist (create an ADR if any apply):

- Core semantics or boundary change (Result/Effect/Computation/Injector)
- Public API change or new error type
- Compatibility boundary change (compat/stdlib/extensions)
- Performance budget or observability contract change
- New extension DSL or adapter contract

______________________________________________________________________

## Next Step Plan - Sustainment and Expansion

### Phase 0: SSOT continuity

- Snapshot ADR set before further edits.
- Keep `ADR_INDEX.md` and `ADR_DEPENDENCY_MAP.md` aligned with accepted ADRs.
- Keep data-platform guides aligned with ADR-034/ADR-035 and Appendix A.
- Keep app-layer minimization patterns aligned with `guides/usage/03_ENTERPRISE_POSITIONING.md` and `guides/usage/01_CODE_EXAMPLES.md`.

### Phase 1: Policy registry sustainment

- Maintain `di_effect_data/policy/registry.toml` as the key-level SSOT for metadata.
- Regenerate Appendix A from the registry and keep optional JSON export generation.
- Keep policy registry lint and export validation wired into extension CI.

### Phase 2: Ecosystem delivery (per ecosystem plan)

- Implement Tier 3/4/5 adapters and integrations (web/db/cloud/stream/distributed/dataframe/governance).
- Add parity suites per orchestrator beyond the baseline adapter.

### Phase 3: Long-horizon quality

- Maintain performance checks and law checks.
- Preserve Python 3.6-3.13 compatibility and keep coverage/quality gates green.

______________________________________________________________________

## Conclusion

The optimal balance is a minimal, deterministic core (five-layer runtime, Result and Effect as the only FP abstractions) with explicit DI contracts and strong testability, while delegating breadth and integration to extension packages. Field metaphors are removed, compatibility is centralized in di-effect-compat, and pipeline/orchestration are extension-only with strict metadata governance and parity checks.

______________________________________________________________________

## Acceptance Summary

- SSOT/MECE are enforced; every invariant maps to a primary ADR.
- Accepted ADRs do not depend on Draft ADRs.
- Minimal app workflow is stable and extension-free.
- Field facade is removed; core contracts absorb required capabilities.
- Integrations remain optional and lazy; core error boundaries are preserved.
- Pipeline DSL and orchestration adapters remain extension-only with deterministic parity.
- Metadata policy precedence is explicit; CI is strict; runtime warns and preserves unknown keys.

**Continued**:

- Performance and law checks are enforced across Python 3.6-3.13 (performance targets referenced by ADR-013/022/023).
- Core exposes Result and Effect only; FP adapters remain extension-only.
- Core diagnostics are data-only; no printing or logging side effects in core.
- Implementation gates for ADR-034/ADR-035 are listed in `ADR_DEPENDENCY_MAP.md`; Appendix A is generated from the policy registry and mirrors it.

______________________________________________________________________

## Execution Status

- ADR_AUDIT_REPORT updated for post-acceptance SSOT/MECE: invariants, overlap diagnostics, gap register with acceptance gates, Field capability map, target end state (including performance budget references), and future ADR workflow.

- Field facade removed and ADR-031 renamed; ADR_INDEX/ADR_DEPENDENCY_MAP aligned to the new title and acceptance-gate annotations.

- ADR-034/035 accepted to define pipeline spec + orchestration adapter contracts, metadata validation profiles, governance keys, runtime context normalization, event run keys, and deterministic parity requirements.

- Observability boundary wording clarified to tie hook taxonomy to ADR-027.

- Archive ADR delta review integrated; historical recommendations are mapped to current ADR boundaries with explicit acceptance/rejection.

- App-layer minimization and curated dependency policy reinforced; zero-dependency is not a goal.

- Data-platform guide set explicitly reaffirmed as the intended DSL/orchestration source; policy registry SSOT and Appendix A mirror reinforced.

- Data platform guide (`guides/data-platform/*`) is the intended human-facing source; Appendix A mirrors the policy registry.

- Verify/align core and guides to the FP boundary (Computation as policy wrapper), OpenTelemetry extension boundary, and compat public import path (no core re-exports).

- CI gate wording aligned across audit, index, and dependency map; policy registry lint and optional export validation are enabled; Appendix A mirror verification remains required.

- ADR_TEMPLATE updated with the ADR seed template and trigger checklist.

- Executive Intent, First-Principles Frame, constraints/objectives, optimization model, decision precedence, and pipeline export gate wording tightened for concision while preserving scope.
