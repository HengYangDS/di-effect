# Design: CI Pydoclint Compatibility Dev Toolchain

---

## Decision

Keep pydoclint compatibility in the existing package-owned adapter:

```text
packages/di-effect-tooling/src/di_effect_tooling/python/pydoclint/runner.py
```

Do not solve the hosted failure by adding a CI-only reinstall step, a wrapper import shell, or a
second pydoclint command. The compatibility owner already sits at the correct boundary: it is called
before pydoclint imports in both the pydoclint runner and the dev-toolchain runtime probe.

## Failure Mode

The locked dev environment includes both `docstring-parser==0.18.0` and
`docstring-parser-fork==0.0.14`. Both wheels publish files under `docstring_parser/`. Pip and uv can
materialize different last-writer combinations while still satisfying the same lock. Hosted GitLab
showed a mixed combination where fork parser modules imported `ATTR_KEYWORDS`, `DocstringAttr`, and
`DocstringYields` from base `docstring_parser.common`.

The existing adapter prepared `DocstringAttr`, `DocstringYields`, `Docstring.attrs`,
`Docstring.yields`, and `Docstring.many_yields`, but it missed `ATTR_KEYWORDS` and represented
`DocstringYields` as a direct alias to `DocstringReturns`. That alias is enough for pydoclint module
import in some environments, but it does not accept fork parser calls that pass `yield_name`.

## Implementation Shape

- Project `ATTR_KEYWORDS = {"attr", "attribute"}` when the active common module does not expose it.
- Project `DocstringAttr` as a subclass of the active `DocstringParam` type.
- Project `DocstringYields` as a subclass of the active `DocstringReturns` type that accepts
  `yield_name` and forwards it through `return_name`.
- Project `Docstring.attrs` from `meta` entries whose first parser argument is an attribute keyword,
  rather than returning an unconditional empty list.

This keeps the adapter local to the pydoclint boundary and makes the import probe deterministic
across installer order without changing global dependency resolution.

## Proof

Focused tests must prove:

- pydoclint module import succeeds after adapter installation.
- `ATTR_KEYWORDS`, `DocstringAttr`, and `DocstringYields` are present after the adapter runs.
- fork-style `DocstringYields(..., yield_name=...)` construction works.
- attribute metadata is visible through `Docstring.attrs`.
- the dev-toolchain runtime import probe prepares the adapter before importing pydoclint modules.
