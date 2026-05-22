# Design

## Decision

`di-effect-foundation` is removed rather than renamed or kept as a compatibility shell. Real
abstractions move to their semantic owner:

- `MapBackend` selection belongs in `di_effect_core.runtime.maps.backend`.
- dynamic typing helpers belong in `di_effect_core.typing.dynamic`.
- SDK boundary helpers belong in `di_effect_core.runtime.sdk.boundary`.

Thin wrappers around Python 3.12 stdlib APIs are deleted. Callers use `functools`, `contextlib`,
`datetime`, `importlib.metadata`, `importlib.resources`, `pathlib`, `shlex`, `tomllib`, and
`zoneinfo` directly.

## Rationale

The deleted package mixed two concepts: actual reusable primitives and historical compatibility
indirection. Keeping the package would preserve a stale entity whose only remaining purpose was
caller preservation. Moving the real primitives into core keeps ownership semantic and leaves no
split authority.

## Dependency Model

Packages that import `attrs` now declare `attrs>=26.1.0` directly. `di-effect-core` keeps
`pyrsistent` as the required persistent map backend and exposes `immutables` as an optional core
extra for the accelerated map backend path.

## Governance Model

The portability checks no longer require wrapper imports. They now reject:

- imports from `di_effect_foundation`;
- source-package directories named `di_effect_foundation`;
- retired aliasing around canonical runtime primitives such as map backend selection.

This preserves proof effectiveness without preserving the removed package.
