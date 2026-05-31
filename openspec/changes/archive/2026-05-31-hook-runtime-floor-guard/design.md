# Design: hook-runtime-floor-guard

## Reuse Decision

Reuse the existing top-level `.githooks/<hook-name>` executable surfaces. Git already invokes those
files directly, and the rules explicitly keep executable hook entrypoints at top-level extensionless
paths. The missing mechanism is a pre-import runtime guard, not a new command plane.

## Implementation

- Add `.githooks/_hook/repo/interpreter.py` as the shared hook bootstrap helper.
- Keep the helper intentionally dependency-light and parseable by the old interpreters likely to be
  selected by `/usr/bin/env python`, because its only job under those interpreters is to find or
  explain the canonical Python 3.12 runtime.
- Update each top-level hook entrypoint to call the interpreter guard before importing
  `_hook.repo.loading`.
- Resolve candidate interpreters in this order:

  1. explicit `DI_EFFECT_PYTHON`
  1. active worktree `.pixi/envs/di-effect`
  1. primary `dev` worktree `.pixi/envs/di-effect`

- Set a re-exec marker before replacing the process to avoid recursion.
- On failure, emit a clear Python 3.12 floor message that points to `di-effect env python --ensure`.

## Risk

The bootstrap helper must not become a broad compatibility layer. Tests cover only the supported
boundary: old interpreters can parse the helper far enough to re-exec or fail with an actionable
message; all real hook behavior still runs under the canonical Python 3.12 runtime.
