# di-effect-core

Core runtime for di-effect (Effect + DI).

This package is intentionally small and stable. Extensions live in other packages.

Optional extras:
- graph: `networkx` for advanced cycle analysis.
- makefun: signature-preserving wrappers.
- wrapt: signature-preserving wrappers (alternative to makefun).
- orjson: faster graph JSON exports (python >= 3.7).
- immutables: fastest map backend via `di-effect-compat[immutables]`.
- all: all core optional extras.
