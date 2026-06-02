# Proposal: CI Dev-Toolchain Pydoclint Compatibility

---

## Why

GitLab pipeline `2280` for `dev` failed in the hosted `docs` job on commit `6ad8edf17` while local
pre-push full policy had passed. The failing command was
`di-effect repo check runtime dev-toolchain` after the hosted job installed the locked dev
requirements.

The trace showed the pydoclint compatibility probe failing before it could import pydoclint modules:

```text
import failed for pydoclint command-plane compatibility: compatibility adapter: cannot import name
'DocstringAttr' from 'docstring_parser.common'
```

The existing adapter handled a loaded `docstring_parser.common` module missing pydoclint fork
symbols. It did not handle the stricter hosted shape where `docstring_parser` package initialization
itself imports a fork-style parser module before `common` has been patched.

## What Changes

In scope:

- Extend the existing repo-owned pydoclint compatibility adapter so it can load
  `docstring_parser.common` directly from the package search path when normal package initialization
  fails.
- Reset failed `docstring_parser` package import state while preserving the patched `common` module,
  so subsequent pydoclint imports see the compatibility symbols.
- Add a focused unit test that builds a mixed `docstring_parser` package where `__init__` imports a
  parser module requiring `DocstringAttr` before the package can finish initializing.
- Strengthen the runtime-readiness spec so the dev-toolchain probe must cover package-init failure,
  not only post-import attribute patching.

Out of scope:

- Replacing pydoclint.
- Changing docstring policy.
- Migrating the pydoclint command itself to Cyclopts.
- Reworking hosted CI dependency caching.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=pydoclint-dev-toolchain-compatibility; reuse=extend; change=the
  existing pydoclint compatibility adapter remains the single owner, with stronger bootstrap
  behavior before package initialization completes.

## Impact

- Runtime implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/python/pydoclint/runner.py`

- Tests:

  - `tests/unit/di_effect_tooling/python/pydoclint/test_runner.py`
  - `tests/unit/di_effect_tooling/repo/runtime/checks/test_dev_toolchain.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`
