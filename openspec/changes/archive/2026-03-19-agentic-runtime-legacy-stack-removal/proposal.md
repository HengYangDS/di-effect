---
id: CHG-20260319-agentic-runtime-legacy-stack-removal
status: accepted
owner: unassigned
date: 2026-03-19
summary: Remove legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter from active Docker-first agentic runtime stack and align contracts.
links:
  spec:
  decision:
ssot_refs: []
---

# Agentic runtime legacy stack removal

---

## Summary

- Remove legacy task/decomposition/goal-synthesis build stages from
  `tools/agentic/Dockerfile`.

- Remove corresponding services from
  `tools/agentic/docker-compose.agentic-tools.yml`.

- Update runtime contract checks and tests to enforce the converged
  `openspec + specfact(optional)` stack.

- Remove legacy runtime env keys from `.config/env/tools/.env.tools.example`.
- Update runtime/readme docs to match the converged stack.

---

## Why

- Rapidly converge active runtime surface to local-first decoupled target.
- Eliminate legacy component residue from active runtime and contract checks.
- Prevent silent reintroduction through CI gate token checks.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/scripts/test_check_agentic_toolchain_runtime.py`
- `python -m scripts.checks.check_agentic_toolchain_runtime`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [tools/agentic/Dockerfile](../../../../tools/agentic/Dockerfile)
- [tools/agentic/docker-compose.agentic-tools.yml](../../../../tools/agentic/docker-compose.agentic-tools.yml)
- [tools/agentic/README.md](../../../../tools/agentic/README.md)
- [tools/README.md](../../../../tools/README.md)
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- [scripts/checks/check_agentic_toolchain_runtime.py](../../../../scripts/checks/check_agentic_toolchain_runtime.py)
- [tests/unit/scripts/test_check_agentic_toolchain_runtime.py](../../../../tests/unit/scripts/test_check_agentic_toolchain_runtime.py)
- docs/ssot/planning/02/08-agentic-toolchain-runtime-stack.md

---

## Spec Delta

- None (runtime stack contraction + contract update).

---

## Risks

- Medium: operators relying on removed legacy services must migrate to control-plane workflow.

---

## Rollback

- Re-add removed runtime stages/services and restore prior contract tokens in one revert commit.

---

## Migration Notes

- Active runtime now exposes only `openspec` and optional `specfact` service.
- Legacy adapters are documented as removed from active path.

---

## Evidence

- [tests/unit/scripts/test_check_agentic_toolchain_runtime.py](../../../../tests/unit/scripts/test_check_agentic_toolchain_runtime.py)
