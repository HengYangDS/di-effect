# Proposal: CI Pydoclint Compatibility Dev Toolchain

---

## Why

Hosted GitLab pipeline `2254` failed in the `precommit` job before repository hooks ran because
`di-effect repo check runtime dev-toolchain` could not import the pydoclint command-plane
compatibility probe. The failing interpreter had both `docstring-parser==0.18.0` and
`docstring-parser-fork==0.0.14` installed from the locked dev requirements. Those distributions own
the same top-level `docstring_parser` package, so installer order can produce a mixed import surface
where fork parser modules expect compatibility symbols that base `common.py` does not expose.

The repository already owns a pydoclint compatibility adapter. The gap is that the adapter covered
`DocstringAttr` and yield properties, but not the fork parser keyword constant or a
`DocstringYields` constructor that accepts fork-style `yield_name`.

## What Changes

In scope:

- Extend the repo-owned pydoclint compatibility adapter to project the missing fork parser symbols
  onto the active `docstring_parser.common` module before pydoclint imports run.
- Cover the mixed `docstring-parser`/`docstring-parser-fork` import contract with focused unit tests
  and the dev-toolchain runtime probe.
- Record the hosted CI failure mode as a runtime-readiness contract so this class of dependency
  overlay drift stays blocked by local gates.

Out of scope:

- Replacing pydoclint or changing docstring policy.
- Reworking the dev requirements lock beyond the compatibility boundary.
- Migrating the pydoclint CLI from Typer to Cyclopts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=pydoclint-dev-toolchain-compatibility; reuse=extend; change=the
  dev-toolchain pydoclint compatibility probe must prepare the active docstring parser module for
  overlapping `docstring-parser` and `docstring-parser-fork` installations before importing
  pydoclint modules; facet:surface=cli; facet:lifecycle=validation

## Impact

- Runtime implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/python/pydoclint/runner.py`

- Tests:

  - `tests/unit/di_effect_tooling/python/pydoclint/test_runner.py`
  - `tests/unit/di_effect_tooling/repo/runtime/checks/test_dev_toolchain.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`
