---
id: CHG-20260310-agentic-gsd-runtime-adapter
status: draft
owner: architecture-committee
date: 2026-03-10
summary: Extend Docker-first agentic runtime stack with an optional GSD adapter service under the same policy boundary as SpecFact.
links:
  spec: specs/active/0007-enterprise-agentic-collaboration-platform.md
  decision: decisions/active/0006-enterprise-agentic-control-plane.md
ssot_refs:
  - docs/ssot/planning/02/08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md
---

# Agentic GSD Runtime Adapter

## Summary

Added optional GSD runtime integration to the Docker-first agentic toolchain stack. The adapter is
policy-controlled, disabled by default, and enforced through runtime contract checks.

---

## Why

- The selected collaboration stack includes GSD alongside OpenSpec, TaskMaster AI, SpecKitty, and
  SpecFact.
- Runtime support must be explicit in repository infrastructure, not only in planning narrative.
- Optional adapters must remain bounded by environment policy and healthcheck semantics.

---

## Impacted Modules

- `tools/agentic/Dockerfile`
- `tools/agentic/docker-compose.agentic-tools.yml`
- `tools/agentic/README.md`
- `.config/env/tools/.env.tools.example`
- `scripts/checks/check_agentic_toolchain_runtime.py`
- `tests/unit/scripts/test_check_agentic_toolchain_runtime.py`
- `docs/ssot/planning/02/08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md`
- `docs/ssot/planning/02/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md`
- `docs/ssot/planning/02/05_TOOLCHAIN_INTEGRATION_AND_REPLACEMENT_MATRIX.md`
- `docs/ssot/planning/02/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md`
- `docs/ssot/planning/02/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md`
- `docs/ssot/planning/README.md`

---

## Spec Delta

- Added `agentic-gsd` image stage and `gsd` compose service.
- Added policy env keys:
  - `DI_EFFECT_GSD_PIP_REF`
  - `DI_EFFECT_GSD_REQUIRED`
- Updated runtime contract checker and tests to require GSD topology markers.
- Updated SSOT planning docs to treat GSD as an optional adapter in the toolchain runtime stack.

---

## Risks

- If `DI_EFFECT_GSD_REQUIRED=true` is set without a valid install reference, service healthcheck
  fails by design.
- Different GSD distributions may expose a non-`gsd` CLI binary name; this requires policy update
  before enabling hard requirement mode.

---

## Validation

- `python -m ruff check scripts/checks/check_agentic_toolchain_runtime.py tests/unit/scripts/test_check_agentic_toolchain_runtime.py`
- `python -m pytest --no-cov tests/unit/scripts/test_check_agentic_toolchain_runtime.py`
- `python -m scripts.checks.check_agentic_toolchain_runtime`
- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

- Revert this change set as one unit.
- Remove `gsd` service/image references and the two GSD env keys from runtime policy.

---

## Migration Notes

- No runtime behavior changes unless operators set `DI_EFFECT_GSD_PIP_REF` and optionally
  `DI_EFFECT_GSD_REQUIRED=true`.

---

## Evidence

- Runtime contract and doc gate outputs from commands listed in `Validation`.
