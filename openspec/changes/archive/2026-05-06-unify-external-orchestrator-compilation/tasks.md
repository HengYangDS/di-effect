# Tasks: unify-external-orchestrator-compilation

---

## Status

- State: archived
- Progress: 20/20 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the scope is adapter-facing external orchestrator compilation, not kernel runtime
  ownership.
- [x] 0.2 Route the delta directly to `pipeline-ir` with a stable
  `subject=external-orchestrator-compilation`.
- [x] 0.3 Record the shared-plan boundary and the tool-surface convergence decision in design.

---

## Implementation

- [x] 1.1 Introduce the canonical orchestration compilation layer and switch export payload assembly
  to serialize that plan.
- [x] 1.2 Refactor Airflow, Dagster, Prefect, and DolphinScheduler adapters to consume the shared
  plan and expose richer provider-native export formats where appropriate.
- [x] 1.3 Converge tracked Dagster and Prefect tool surfaces on the canonical adapters, and tighten
  Airflow and DolphinScheduler tool wiring where the adapter contract already exists, including
  explicit precompile before projection.
- [x] 1.4 Update package docs, ADR-035, and the data-platform adapter guide to match the new
  compilation model and provider positioning.
- [x] 1.5 Add repository policy coverage for the orchestration package layering and tool-entrypoint
  precompile boundary.
- [x] 1.6 Add the provider registry SSOT for provider versions, image tags, export formats, and
  policy bindings; enforce generated requirements and local-stack runtime drift with focused tests.
- [x] 1.7 Split provider model/projection/dependency seams so manifests, export-format validation,
  and optional dependency probes are derived from the registry instead of platform adapters.
- [x] 1.8 Add mechanism-owned integration registries for stream/reactive, governance/catalog,
  data-quality/transform, observability, AI providers, and MCP/plugin extension surfaces.
- [x] 1.9 Update package extras and generated requirement profiles so supported ecosystem SDK
  versions are registry-backed instead of duplicated in docs or adapter-local optional probes.
- [x] 1.10 Add adapter and data-runtime registries for DB/cache/object-store, tabular/lakehouse,
  schedule, and distributed-compute integrations so quant data-platform IO is not a residual
  parallel dependency surface.
- [x] 1.11 Add network connector mechanisms for HTTP API, FTP, and SFTP so vendor/API data ingress
  is governed by data-runtime registry facts, IO specs, connector registration, and metadata policy
  instead of ad hoc transport code.
- [x] 1.12 Add connector semantics SSOT so source/sink field requirements, policy enums, IO specs,
  and object-store registration do not drift through parallel type lists.

---

## Validation

- [x] 2.1 Run focused pytest for the orchestration adapter package, including the new native-export
  stub tests and payload contract updates.
- [x] 2.2 Run `openspec validate --changes`.
- [x] 2.3 Review changed tool and docs surfaces for drift against the new compilation boundary.
- [x] 2.4 Run focused ecosystem registry, plugin, requirement, and MCP validation after the broader
  mechanism registry updates.

---

## Closeout

- [x] 3.1 Archive the change after integration once the wider task branch is ready to close.
