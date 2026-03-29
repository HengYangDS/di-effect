---
id: CHG-20260310-agentic-gsd-runtime-adapter
status: draft
owner: architecture-committee
date: 2026-03-10
summary: Extend Docker-first agentic runtime stack with an optional legacy goal synthesis adapter service under the same policy boundary as SpecFact.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - docs/ssot/planning/02/08-agentic-toolchain-runtime-stack.md
---

# Agentic legacy goal synthesis adapter Runtime Adapter

---

## Summary

Added optional legacy goal synthesis adapter runtime integration to the Docker-first agentic
toolchain stack. The adapter is policy-controlled, disabled by default, and enforced through runtime
contract checks.

---

## Why

- The selected collaboration stack includes legacy goal synthesis adapter alongside OpenSpec, legacy
  task orchestrator, legacy parallel spec runner, and SpecFact.

- Runtime support must be explicit in repository infrastructure, not only in planning narrative.
- Optional adapters must remain bounded by environment policy and healthcheck semantics.

---

## Impacted Modules

- [tools/agentic/Dockerfile](../../../../tools/agentic/Dockerfile)
- [tools/agentic/docker-compose.agentic-tools.yml](../../../../tools/agentic/docker-compose.agentic-tools.yml)
- [tools/agentic/README.md](../../../../tools/agentic/README.md)
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- [scripts/checks/check_agentic_toolchain_runtime.py](../../../../scripts/checks/check_agentic_toolchain_runtime.py)
- [tests/unit/scripts/test_check_agentic_toolchain_runtime.py](../../../../tests/unit/scripts/test_check_agentic_toolchain_runtime.py)
- `docs/ssot/planning/02/08-agentic-toolchain-runtime-stack.md`
- `docs/ssot/planning/02/04-enterprise-agentic-full-picture-blueprint.md`
- `docs/ssot/planning/02/05-toolchain-integration-and-replacement-matrix.md`
- `docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md`
- `docs/ssot/planning/02/13-information-architecture-canonicalization-plan.md`
- `docs/ssot/planning/README.md`

---

## Spec Delta

- Added `agentic-gsd` image stage and `gsd` compose service.
- Added policy env keys:

  - `DI_EFFECT_GSD_PIP_REF`
  - `DI_EFFECT_GSD_REQUIRED`

- Updated runtime contract checker and tests to require legacy goal synthesis adapter topology
  markers.

- Updated SSOT planning docs to treat legacy goal synthesis adapter as an optional adapter in the
  toolchain runtime stack.

---

## Risks

- If `DI_EFFECT_GSD_REQUIRED=true` is set without a valid install reference, service healthcheck
  fails by design.

- Different legacy goal synthesis adapter distributions may expose a non-`gsd` CLI binary name; this
  requires policy update before enabling hard requirement mode.

---

## Validation

- `python -m ruff check scripts/checks/check_agentic_toolchain_runtime.py tests/unit/scripts/test_check_agentic_toolchain_runtime.py`
- `python -m pytest --no-cov tests/unit/scripts/test_check_agentic_toolchain_runtime.py`
- `python -m scripts.checks.check_agentic_toolchain_runtime`
- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

- Revert this change set as one unit.
- Remove `gsd` service/image references and the two legacy goal synthesis adapter env keys from
  runtime policy.

---

## Migration Notes

- No runtime behavior changes unless operators set `DI_EFFECT_GSD_PIP_REF` and optionally
  `DI_EFFECT_GSD_REQUIRED=true`.

---

## Evidence

- Runtime contract and doc gate outputs from commands listed in `Validation`.
