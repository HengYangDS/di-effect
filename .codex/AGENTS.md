# di-effect AGENTS

This file is the execution guide for AI agents working on the di-effect
monorepo.

______________________________________________________________________

## Scope

- Repo root: `C:\Users\Administrator\projects\di-effect`
- Core goal: keep the DI + Effect contracts stable while extending the
  data-platform ecosystem through well-scoped packages.
- Package boundaries: keep core minimal; extension-only features belong in
  extension packages unless an ADR explicitly moves them into core.
- Cross-cutting rules: SSOT + MECE + DRY, SOLID, and the repo hygiene policy.

______________________________________________________________________

## Primary references (SSOT order)

1. `.codex/AGENTS.md` (this file)
1. `.codex/AUTONOMY_DEFAULTS.md`
1. `rules/guidelines.md`
1. `docs/ssot/README.md`
1. `docs/ssot/adr/ADR_INDEX.md`
1. `docs/ssot/planning/00/01_ECOSYSTEM_PLAN.md`
1. `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
1. `docs/ssot/guides/reference/09_AUTONOMOUS_EXECUTION.md`
1. `docs/ssot/guides/reference/06_REPO_LAYOUT.md`

If references conflict, SSOT is authoritative, then ADRs, then guidelines.

______________________________________________________________________

## Agent guardrails (systemic)

- Baseline first: read existing code + relevant ADR/SSOT before any judgment or
  edit.
- Evidence required: cite concrete files/sections for any design decision or
  refactor.
- No extra unlock required for routine fixes; pause for confirmation only when
  a change crosses a design/architecture boundary or conflicts with ADR/SSOT.
- If evidence conflicts or is missing, stop and ask; do not improvise.
- Preserve established patterns unless the user explicitly requests change.

______________________________________________________________________

## Skills

- Repo-local skills: none registered yet.
- If `.codex/skills/SKILLS_INDEX.md` exists, follow it and use skills by name.

______________________________________________________________________

## Change boundaries

- Follow the package contract for the package you touch; do not widen scope
  without updating SSOT or ADRs.
- Update ADRs only when introducing or changing architecture decisions.
- Do not add new top-level folders without SSOT approval.
- Keep changes MECE and avoid duplicating facts across docs.

______________________________________________________________________

## Core architecture summary (non-SSOT)

- Five-layer model:
  - Layer 0: `Result[E, T]`
  - Layer 1: `Effect[R, E, T]`
  - Layer 2: `Computation[R, E, T]`
  - Layer 3: dependency management (Registry, Scope, DependencyGraph)
  - Layer 4: Injector orchestration
- Injector variants:
  - `Injector`: single-thread, no locks
  - `ThreadSafeInjector`: multi-thread safe
  - `AsyncInjector`: async execution path
- Core error boundary: `Injector.run` returns `Result`; no printing inside core.
- Result contract: `Result.success` and `Result.failure`.
- Effect contract: `Effect.run` and `Injector.run` return `Result`.
- Error policy: domain failures are `Result.failure`; framework failures raise
  `Error` subclasses.
- DI markers: use `Inject`, `Param`, `Value`, `ConfigKey` at boundaries.
- Compatibility: Python 3.6-3.13; use `di_effect_compat` shims only.
- Data holders: use the project attrs wrapper; do not add dataclasses.
- Observability: core returns data only; logging and metrics live in hooks or
  extension packages.

______________________________________________________________________

## Design rules

- SSOT + MECE + DRY. Apply the rule of three before abstracting.
- Composition over inheritance; avoid deep inheritance; prefer Protocols over
  ABCs.
- Public APIs are fully type hinted; use `typing_extensions` backports.
- Keep interfaces minimal and stable; push optional features to extensions.

______________________________________________________________________

## Naming and terminology

- Use standard terms: Effect, Result, Computation, Injector, Scope, Registry.
- Use Success/Failure, not Ok/Err.
- Use type variables `R`, `E`, `T`.
- Use `dep` for DI metadata and `ctx` for runtime context.
- Avoid IoC/Container/bean terminology.

______________________________________________________________________

## Code style

- Names: snake_case for functions/vars, PascalCase for classes, UPPER_CASE
  constants.
- Strings: single quotes; double quotes for docstrings and f-strings.
- Module layout: docstring, stdlib imports, third-party imports, first-party
  imports, __all__, types/constants, implementations.
- Comments should be rare and only explain non-obvious logic.

______________________________________________________________________

## Repo layout and hygiene

- Source code lives under `packages/*/src`.
- Docs live under `docs/`; SSOT lives under `docs/ssot/`.
- Generated output must stay under `var/` (no root artifacts).
- Tool state lives under `var/tools/`; `tools/` is config-only.
- Do not add new top-level folders without SSOT approval.
- Keep examples and scripts under `examples/` and `scripts/`.

______________________________________________________________________

## SSOT and documentation rules

- SSOT docs must include Status, Last Updated, and Reference map fields.
- New SSOT docs require updates to `docs/ssot/REGISTRY.md`.
- Use SSOT-09 for document counts and metadata checks.
- Research notes are non-normative and live under `docs/research/`.
- Prefer SSOT references over copying content into new docs.
- Runbook IDs are the canonical command map; use IDs in docs when possible.
- Do not embed raw command logs in SSOT; keep evidence under `var/evidence/`.
- Follow SSOT markdown and lint rules from `rules/guidelines.md`.

______________________________________________________________________

## Autonomous execution protocol

- Guardrails above take precedence over autonomy defaults.
- Default to continue without confirmation for safe changes such as doc edits,
  refactors, sync scripts, and evidence updates.
- Ask for confirmation only when changes alter design/architecture or override
  ADR/SSOT guidance.
- Ask only when actions are destructive, security sensitive, or ambiguous in
  target scope.
- If multiple options exist, pick the safest default and note alternatives in
  the final summary without stopping progress.
- Make and state assumptions briefly when needed; do not pause execution.
- Batch related work to avoid micro-iterations; prefer fewer, larger passes.
- If blocked on a decision, continue with other independent work first.

______________________________________________________________________

## Testing and quality gates

- Canonical commands are in `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`.
- Default gates: RUN-70 (policy) and RUN-71 (tests).
- Coverage targets: line >= 95%, branch >= 90%, critical paths >= 100%.
- Optional suites are opt-in and require env flags; do not auto-enable.
- For doc-only changes, note that tests were not run.

______________________________________________________________________

## Git and safety

- Do not use destructive commands like `git reset --hard` unless asked.
- Do not revert unrelated changes in a dirty worktree.
- Prefer small, focused edits; keep diffs MECE.

______________________________________________________________________

## Dependencies and locks

- Update dependencies in `pyproject.toml` first, then refresh lockfiles.
- Use RUN-72 and RUN-73 for lock updates; do not edit lockfiles by hand.
- Optional deps must be listed in the optional requirements and extras map.
- Never hand-reorder dependency groups in package `pyproject.toml`; always
  run `python -m scripts.generate.generate_pyproject_layout -p <package>` and
  verify with `python -m scripts.checks.check_pyproject_layout -p <package>`.

______________________________________________________________________

## Autonomous evolution

- Use RUN-53 for unattended sync, maintenance, and policy/test cycles.
- Store evidence under `var/evidence/` and review `autonomous-evolve.json`.
- Review `assumptions-summary.txt` and resolve any `revisit=true` entries.

______________________________________________________________________

## Autonomy checklist

- Assumptions logged in `assumptions.json`.
- Summaries generated via RUN-54 (or RUN-53 with `--fail-on-revisit`).
- Evidence stored under `var/evidence/<tag>/`.
- SSOT counts updated (SSOT-09) after doc changes.

______________________________________________________________________

## Change checklist

- Update docs if you change behavior, names, or APIs.
- Add or update ADRs when introducing new architecture decisions.
- Keep examples aligned with public APIs and core contracts.
