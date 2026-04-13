# Design: Lock full policy full scan

## Context

The repository exposes two valid but different execution surfaces:

1. proof-lane orchestration through `python -m scripts.run.run_policy`; and
1. direct step invocation such as `python -m scripts.checks.check_module_layout`.

The direct module-layout command keeps a local-iteration convenience default: changed-only unless
`DI_EFFECT_MODULE_LAYOUT_FULL=1` is set. That default is acceptable only when it remains local to
the direct step surface.

The failure mode appeared when full-lane orchestration reused that step without an explicit
full-scan override. The lane then advertised release-readiness semantics while one governed step
could still execute with changed-only scope.

______________________________________________________________________

## Decisions

1. Lane semantics outrank step defaults.
   `run_policy --mode full` owns the execution contract for governed full-scan steps.
1. Direct-step ergonomics remain local.
   `RUN-95` may keep its direct changed-only default outside the full lane, with
   `DI_EFFECT_MODULE_LAYOUT_FULL=1` as the explicit full-scan opt-in.
1. Orchestrators own explicit overrides.
   If a governed step needs env injection to preserve repo-wide semantics inside a full lane, the
   orchestration layer must provide it and make the resulting contract auditable.
1. Operator docs must name the distinction.
   RUN-01 documents lane semantics; RUN-95 and quick guides document direct-command behavior
   without redefining RUN-01.

______________________________________________________________________

## Verification

- `openspec validate --changes`
- `python -m scripts.run.run_policy --mode fast --changed-only`
- `python -m scripts.run.run_policy --mode full`
