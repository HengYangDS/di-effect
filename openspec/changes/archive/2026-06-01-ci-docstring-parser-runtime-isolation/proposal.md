# Proposal: CI Docstring Parser Runtime Isolation

---

## Why

The hosted GitLab `master` pipeline for commit `d95f49d12` exposed a 3.12-only import failure after
local commit and push gates had already passed:

```text
ImportError: cannot import name 'DocstringAttr' from 'docstring_parser.common'
```

The failure appeared while rendering root command help, not while executing pydoclint directly. That
means the repository has a late runtime-dependency conflict: Cyclopts uses the official
`docstring-parser` distribution while pydoclint expects fork-only symbols from the same
`docstring_parser` import package. The current pydoclint runner patches some compatibility symbols,
but it does not prove the full import contract before hosted matrix tests start.

## What Changes

In scope:

- Extend the repo-owned pydoclint compatibility runner to provide the missing fork-era
  `DocstringAttr` surface when the official `docstring-parser` package is installed.
- Add a focused runtime/import proof for the pydoclint and command-plane help boundary that can fail
  before the full remote portability test sweep.
- Keep Cyclopts in the existing bounded pilot; this change does not expand the pilot command set.
- Document the runtime-readiness requirement so future dependency conflicts move into an explicit
  proof lane instead of surfacing only after remote publication.

Out of scope:

- Replacing pydoclint or removing the pydoclint gate.
- Global Typer-to-Cyclopts migration.
- Changing Python runtime floor or portability lane semantics.
- Adding a new compatibility wrapper or alternate command surface.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=ci-command-plane-import-readiness; reuse=extend; change=hosted and
  local portability proofs must cover command-plane import readiness and the pydoclint
  docstring-parser compatibility boundary before broad tests rely on help rendering;
  facet:surface=cli; facet:lifecycle=validation

## Impact

- Runtime adapter:

  - `packages/di-effect-tooling/src/di_effect_tooling/python/pydoclint/runner.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/python/cli/pydoclint.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/dev_toolchain.py`

- Tests:

  - `tests/unit/di_effect_tooling/python/pydoclint/test_runner.py`
  - `tests/unit/di_effect_tooling/repo/runtime/checks/test_dev_toolchain.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`
