# Design

## Owner Boundary

The fix stays in:

```text
packages/di-effect-tooling/src/di_effect_tooling/python/pydoclint/runner.py
```

That module already owns the repo's pydoclint compatibility boundary. Adding a new wrapper or a
second dev-toolchain-specific patcher would split authority and make future pydoclint dependency
drift harder to prove.

## Failure Shape

The hosted `docs` job installed both `docstring-parser==0.18.0` and `docstring-parser-fork==0.0.14`.
Those wheels publish the same top-level `docstring_parser` package. One valid mixed installation
shape is:

- `docstring_parser.common` comes from the official parser distribution and lacks `DocstringAttr`,
  `DocstringYields`, and `ATTR_KEYWORDS`.
- another package module, imported during `docstring_parser.__init__`, expects the fork symbols to
  exist in `common`.

In that shape, `import docstring_parser.common` can fail before the adapter gets a module object to
patch, because Python executes the package `__init__` before returning the submodule import.

## Mechanism

The adapter now attempts the normal `import_module('docstring_parser.common')` first. If that fails
with a `docstring_parser.common` bootstrap error, it:

1. finds the `docstring_parser` package spec from `sys.path`;
1. finds and executes `docstring_parser.common` directly from the package search locations;
1. installs the normal compatibility symbols onto that `common` module;
1. removes failed parent and sibling `docstring_parser` module state while preserving the patched
   `docstring_parser.common` entry.

Subsequent package imports can then run `docstring_parser.__init__` and fork-style parser modules
against the already patched `common` module.

## Proof

- Focused runner tests simulate a mixed package whose `__init__` fails unless `common` is patched
  before package initialization completes.
- Existing pydoclint runner tests still prove attribute, yield, and side-effect boundaries.
- The dev-toolchain runtime check proves the installed interpreter remains import-ready.
