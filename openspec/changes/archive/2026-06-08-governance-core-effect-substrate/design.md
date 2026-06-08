# Design: Governance Core Effect Substrate

---

## Context

The terminal architecture requires governance to follow the same DI-Effect grammar as the rest of
the repository: declaration, typed context, effect program, injected handler environment, result,
evidence, and fact publication. Core already owns most of those primitives. The missing piece is a
small policy-runtime adapter that binds repo governance checks to core capabilities.

---

## Decisions

- Keep the substrate in `di_effect_tooling.repo.policy.runtime.effect_substrate` because it is a
  tooling governance consumer of core, not a new core abstraction.
- Use core `Effect` as the program boundary.
- Use core `PolicyContext` and `PolicyRule` for rule evaluation.
- Use core `Clock` and `EventBus` as injected environment capabilities.
- Model evidence publication as an injected `EvidenceSink` protocol because no durable evidence
  store is activated in this phase.
- Keep `__init__.py` declaration-only; callers import concrete modules directly.

---

## Non-Claims

- This change does not make every policy check effect-native yet.
- This change does not add a Chronicle store.
- This change does not add an event transport.
- This change does not change policy command semantics.

---

## Verification

- `python -m pytest --no-cov
  tests/unit/di_effect_tooling/repo/policy/runtime/effect_substrate/test_program.py`
- `python -m ruff check
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/effect_substrate
  tests/unit/di_effect_tooling/repo/policy/runtime/effect_substrate`
- `di-effect repo check layout module-layout --changed-only --no-cache`
