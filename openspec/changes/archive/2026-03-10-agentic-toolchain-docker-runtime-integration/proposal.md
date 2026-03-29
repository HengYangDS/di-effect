---
id: CHG-20260310-agentic-toolchain-docker-runtime-integration
status: draft
owner: architecture-committee
date: 2026-03-10
summary: Add Docker-first runtime surfaces for OpenSpec, legacy task orchestrator, legacy parallel spec runner, and optional SpecFact adapter; wire runtime contracts into planning and rollout gates.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - docs/ssot/planning/02/05-toolchain-integration-and-replacement-matrix.md
  - docs/ssot/planning/02/06-unattended-execution-full-roadmap.md
  - docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md
  - docs/ssot/planning/02/08-agentic-toolchain-runtime-stack.md
  - docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md
---

# Agentic Toolchain Docker Runtime Integration

---

## Summary

Implemented Docker-first runtime integration for external agentic toolchain components so planning
and runtime are consistent. Added deterministic image build inputs, compose services, and rollout
gate contract checks.

---

## Why

- Previous planning selected OpenSpec, legacy task orchestrator, legacy parallel spec runner, and
  SpecFact adapter roles but did not provide executable runtime surfaces in repository tooling.

- Missing runtime assets caused a structural gap between strategy docs and actual operations.
- Runtime governance requires explicit, testable contract checks rather than implicit assumptions.

---

## Impacted Modules

- [tools/autonomy/Dockerfile](../../../../tools/autonomy/Dockerfile)
- [tools/agentic/Dockerfile](../../../../tools/agentic/Dockerfile)
- [tools/autonomy/README.md](../../../../tools/autonomy/README.md)
- [tools/agentic/docker-compose.agentic-tools.yml](../../../../tools/agentic/docker-compose.agentic-tools.yml)
- [tools/agentic/README.md](../../../../tools/agentic/README.md)
- [tools/README.md](../../../../tools/README.md)
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- [scripts/checks/check_agentic_toolchain_runtime.py](../../../../scripts/checks/check_agentic_toolchain_runtime.py)
- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [tests/unit/scripts/test_check_agentic_toolchain_runtime.py](../../../../tests/unit/scripts/test_check_agentic_toolchain_runtime.py)
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)
- `docs/ssot/planning/02/README.md`
- `docs/ssot/planning/02/05-toolchain-integration-and-replacement-matrix.md`
- `docs/ssot/planning/02/06-unattended-execution-full-roadmap.md`
- `docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md`
- `docs/ssot/planning/02/08-agentic-toolchain-runtime-stack.md`
- `docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md`
- `docs/ssot/REGISTRY.md`
- `docs/ssot/_meta/registry.toml`

---

## Spec Delta

- Added agentic toolchain compose stack and runtime README under `tools/agentic/`.
- Added dedicated Docker image targets for:

  - OpenSpec (`di-effect-agentic-openspec:local`)
  - legacy task orchestrator (`di-effect-agentic-taskmaster:local`)

- legacy parallel execution helper (removed image)

  - SpecFact adapter (`di-effect-agentic-specfact:local`)

- Removed external agentic CLI payload from autonomy runtime image to enforce runtime boundary
  separation.

- Removed autonomy-runtime coupling from agentic stack (`tools/autonomy/scripts` reuse and
  autonomy-specific compose environment keys).

- Added optional SpecFact install adapter via `DI_EFFECT_SPECFACT_PIP_REF`.
- Added runtime contract check: `python -m scripts.checks.check_agentic_toolchain_runtime`.
- Added rollout stage enforcement step for agentic runtime contract in `runtime_enforcement`.
- Added planning SSOT runtime document: `08-agentic-toolchain-runtime-stack.md` and registered it as
  `DOC-PLAN-053`.

---

## Risks

- Image build time increases due to added npm and pip dependencies.
- If a provided SpecFact reference is invalid and `DI_EFFECT_SPECFACT_REQUIRED=true`, runtime
  healthcheck fails by design.

- Tool upstream version changes may require pin updates for reproducibility.

---

## Validation

- `python -m scripts.checks.check_agentic_toolchain_runtime`
- `pytest --no-cov tests/unit/scripts/test_check_agentic_toolchain_runtime.py tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m scripts.run.run_markdown_format --check` `docs/ssot/REGISTRY.md`
  `docs/ssot/planning/02/README.md`
  `docs/ssot/planning/02/05-toolchain-integration-and-replacement-matrix.md`
  `docs/ssot/planning/02/06-unattended-execution-full-roadmap.md`
  `docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md`
  `docs/ssot/planning/02/08-agentic-toolchain-runtime-stack.md`
  `docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md`
  `openspec/changes/archive/2026-03-10-agentic-toolchain-docker-runtime-integration/`

- `python -m scripts.checks.check_doc_registry`
- `python -m scripts.docs.generate_ssot_views --check`
- `python -m scripts.checks.check_opaque_stage_markers`
- `python -m scripts.run.run_doc_checks_fast` `docs/ssot/planning/02/README.md`
  `docs/ssot/planning/02/05-toolchain-integration-and-replacement-matrix.md`
  `docs/ssot/planning/02/06-unattended-execution-full-roadmap.md`
  `docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md`
  `docs/ssot/planning/02/08-agentic-toolchain-runtime-stack.md`
  `docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md` `docs/ssot/REGISTRY.md`
  `openspec/changes/archive/2026-03-10-agentic-toolchain-docker-runtime-integration/`

- `python -m scripts.maintenance.run_cutover_stage_rollout --keep-going --env-file .config/env/tools/.env.tools.local`

---

## Rollback

- Revert this change set as one unit.
- Remove `tools/agentic/` stack and runtime check command from rollout stage if rollback is
  required.

---

## Migration Notes

- Existing operations can keep current autonomy runtime flow unchanged.
- To enable external tool runtime stack, start `tools/agentic/docker-compose.agentic-tools.yml`.
- For SpecFact, provide a valid install reference through `DI_EFFECT_SPECFACT_PIP_REF` before
  setting `DI_EFFECT_SPECFACT_REQUIRED=true`.

---

## Evidence

- Cutover rollout report: `var/artifacts/autonomy/cutover_stage_rollout_report.json`
