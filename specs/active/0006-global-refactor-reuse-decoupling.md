---
id: SPEC-0006-global-refactor-reuse-decoupling
status: accepted
owner: unassigned
date: 2026-03-08
summary: Provide a MECE responsibility lattice across `packages/`, `scripts/`, `examples/`, `tools/`, `tests/` so ownership and dependency direction are unambiguous.
links:
  decision:
  change: changes/active/2026-03-03-global-refactor-foundation.md
ssot_refs: []
---

# Global Refactor: Reuse + Decoupling Across `packages/`, `scripts/`, `examples/`, `tools/`, `tests/`

## Summary

- Provide a MECE responsibility lattice across `packages/`, `scripts/`, `examples/`, `tools/`, `tests/` so ownership and dependency direction are unambiguous.

---

## Context

This repo already enforces strong hygiene and layering (SSOT, guidelines, policy gates), but there
is still high leverage in making reuse and boundaries *systematic* across the five main code
domains:

- `packages/`: product/runtime libraries
- `scripts/`: repo automation entrypoints
- `examples/`: reference implementations and end-to-end usage
- `tools/`: config and templates for external systems
- `tests/`: verification suites and fixtures

The primary pain point is not missing abstractions in isolation; it is **inconsistent placement of
shared logic** and **inconsistent internal layouts** across domains. This creates avoidable
duplication, increases coupling via copy/paste, and makes extension packages slower to add safely.

References:

- Guidelines entrypoint: [rules/guidelines.md](../../rules/guidelines.md)
- Repo layout and artifact policy: [docs/ssot/guides/reference/06_REPO_LAYOUT.md](../../docs/ssot/guides/reference/06_REPO_LAYOUT.md)
- Runbook registry (canonical commands): [docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md](../../docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md)
- Agent constraints (authority order, change boundaries): [rules/agents/AGENTS.md](../../rules/agents/AGENTS.md)

---

## Goals

- Provide a MECE responsibility lattice across `packages/`, `scripts/`, `examples/`, `tools/`,
  `tests/` so ownership and dependency direction are unambiguous.
- Establish **SSOT placement rules** for shared code:
  - Runtime abstractions: `di_effect_core` / `di_effect_stdlib`
  - Repo automation and execution glue: `di_effect_tooling`
  - Test fixtures/helpers: `di_effect_test`
  - Domain-specific integration glue: stays within the owning capability package
- Define a standard internal layout pattern for capability packages (ports/adapters/providers),
  aligned with the existing DI + optional-dependency contracts.
- Reduce duplication in automation by extracting reusable workflow primitives into
  `di_effect_tooling` and keeping `scripts/` as thin wrappers.
- Improve developer throughput and performance of gates by:
  - caching expensive inventory/discovery steps
  - parallelizing independent checks where safe
  - standardizing subprocess execution helpers

---

## Non-Goals

- Change DI/Effect runtime contracts (Result/Effect/Injector) without ADR alignment.
- Add new top-level directories (SSOT approval required).
- Introduce import-time side effects in library modules.
- Add package-root re-exports (explicit submodule imports remain required).

---

## Scope

This spec defines a **phased, destructive refactor plan**. The destructive element is primarily
*file moves, renames, and dependency direction enforcement* (not changing core DI/Effect semantics).

### Phase 0 (Foundation) - Tooling Primitives (low risk)

- Add/extend `di_effect_tooling.process.*` primitives to unify:
  - timed command execution
  - output capture and structured results
  - timeout normalization
- Add unit tests for the new primitives.
- Migrate the highest-churn scripts (policy, tests, docs, CLI smoke) to the shared primitives.

### Phase 1 (Scripts/Tools) - Thin Wrappers Only (medium risk)

- Move reusable script logic out of `scripts/` into `di_effect_tooling` subpackages:
  - inventory discovery
  - step orchestration and timing
  - environment and evidence wiring
- Keep `scripts/*` as CLI entrypoints only:
  - parse args
  - assemble `CommandSpec`/`StepSpec`
  - call `di_effect_tooling.*` functions
- Enforce: scripts must not implement domain logic (only orchestration).

### Phase 2 (Examples) - Shared `_shared` Runtime (medium risk)

- Introduce `examples/_shared/` (private) helpers:
  - injector construction and common wiring patterns
  - evidence/logging helpers for reproducible runs
  - deterministic config/env loading for example stacks
- Update example modules to reuse `_shared` helpers (Rule of Three per example cluster).

### Phase 3 (Tests) - Centralize Fixtures + Test Utilities (medium risk)

- Expand `di_effect_test` to be the SSOT for cross-package fixtures and helper utilities.
- Minimize bespoke fixtures in `tests/`:
  - prefer `pytest_plugins = ['di_effect_test.fixtures']`
  - keep repo-only helpers private under `tests/_shared/`
- Standardize subprocess and git helpers used by tests (prefer package utilities, avoid ad-hoc).

### Phase 4 (Packages) - Capability Layout Normalization (higher risk)

Normalize capability packages towards a consistent internal structure:

- `contracts/` or `ports/`: Protocols, data contracts, type markers
- `adapters/`: optional dependency wrappers (use `di_effect_core.optional`)
- `providers/`: DI registration helpers and wiring
- `runtime/`: business logic and orchestration-free runtime behaviors
- `_internal/`: private helpers (no cross-package imports)

Start with a small batch (2-3 packages) to validate the pattern, then roll forward.

---

## Interfaces

### Implemented in Phase 0

- `di_effect_tooling.process.commands.run_timed_command(...) -> TimedCommandResult`
- `di_effect_tooling.workflow.steps.run_labeled_steps_serial(...) -> int`
- `di_effect_tooling.workflow.steps.run_labeled_steps_partitioned(...) -> int`

### Proposed (Phase 1+)

- `di_effect_tooling.workflow.steps`:
  - `StepSpec` (label, argv, env overrides, cwd, timeout, cache key)
  - `run_steps(...)` (serial/parallel, timing summary, evidence integration)
- `examples/_shared/runtime.py`:
  - `configure_example_logging(...)`
  - `build_example_injector(...)`
- `tests/_shared/git.py` or `di_effect_tooling.git.*` reuse for test git metadata.

---

## Data Contracts

### `TimedCommandResult`

Fields (stable names):

- `argv: Tuple[str, ...]`
- `returncode: int`
- `stdout: str`
- `stderr: str`
- `elapsed: float`
- `timed_out: bool`

---

## Alternatives

- No alternative was promoted to an accepted design record.

---

## Constraints

- Python runtime compatibility: 3.6-3.13.
- Follow module layout header policy and explicit exports (`__all__`).
- Tool state must never land under `tools/`; route to `var/tools/` (SSOT-24).
- All generated artifacts go under `var/` (SSOT-27).

---

## Risks

- Large blast radius from file moves and import-path updates (Phase 2-4).
- Hidden coupling between examples/tests and scripts that is not enforced by import-linter.
- Parallelization can introduce flakiness if shared caches/environment are mutated.

Mitigations:

- Enforce phase gates: migrate 2-3 representative modules first, then expand.
- Add targeted unit tests around shared primitives.
- Keep parallel execution opt-in and bounded (default to serial for safety-critical gates).

---

## Acceptance Criteria

- Validation steps in `Validation` pass and satisfy the defined goals.

---

## Validation

- Phase 0:
  - Run unit tests for `di_effect_tooling.process` additions.
  - Run `python -m scripts.checks.check_spec_deltas`.
- Phase 1+:
  - Run `python -m scripts.run.run_policy --mode fast` during iteration.
  - Run full policy + tests before merging large moves.

---

## Rollout

- Implement Phase 0 fully and land it as the stable base.
- For each subsequent phase:
  - define a scoped batch (paths/packages)
  - add a change note under `changes/` describing migration impact
  - run policy + tests
  - only then expand the batch

---

## Open Questions

- None.

---

## SpecKit Checkpoints

- Intake: capture context, goals, non-goals, and constraints.
- Shape: define scope, interfaces, data contracts, and risks.
- Validate: document validation steps and rollout checks.
- Deliver: record changes and update decisions or ADRs as needed.
