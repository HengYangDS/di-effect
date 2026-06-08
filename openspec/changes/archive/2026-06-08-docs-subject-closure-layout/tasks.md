# Tasks: Docs Subject Closure Layout

---

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-06-09

---

## Change Preparation

- [x] 0.1 Create dedicated `task/docs-subject-closure-layout-20260609` worktree.
- [x] 0.2 Confirm no new platform, no new ledger file, and no broad docs semantic tree rename.
- [x] 0.3 Create OpenSpec change shell and route modified capabilities.

---

## Implementation

- [x] 1.1 Move onboarding docs under `docs/guides/onboarding/` and retire `docs/zones/`.
- [x] 1.2 Update docs metadata, redirects, collections, Sphinx navigation, and portal references.
- [x] 1.3 Extend agent manifest generation for sidecar and policy machine documents.
- [x] 1.4 Extend fact ledger generation with `subject_closures`.
- [x] 1.5 Add MCP subject closure query helpers over generated facts.

---

## Validation

- [x] 2.1 Regenerate DocOS artifacts and inspect drift.
- [x] 2.2 Run focused tests and static checks in the canonical command environment.
- [x] 2.3 Run docs fast checks and Sphinx build after repairing local command-plane dependencies.
- [x] 2.4 Confirm OpenSpec strict validation and whitespace checks.

---

## Validation Evidence

- `./di-effect docs artifacts control --check`
- `./di-effect docs check fast`
- `./di-effect docs build`
- `openspec validate docs-subject-closure-layout --strict`
- `ruff check` on changed Python/test surfaces and `docs/conf.py`
- `pytest --no-cov` on DocOS manifest, fact ledger, SSOT MCP, registry orphan, env command surface,
  and docs runtime config tests
- `git diff --check`
