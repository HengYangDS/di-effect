# Remove Foundation Package

## Summary

Remove `di-effect-foundation` as a runtime package and retire the `di_effect_foundation` namespace.
Python 3.12 is the runtime floor, so thin compatibility wrappers around stdlib APIs and `attrs` no
longer justify a package-level abstraction.

## Why

- The package added a second authority for APIs that are now native to Python 3.12 or are direct
  third-party dependencies.
- The wrapper layer obscured ownership: packages used `attrs`, `tomllib`, `functools`, and
  `importlib` behavior while declaring dependency on a local indirection package.
- Maintaining the package would violate the repository direction to avoid unnecessary entities,
  forwarding shells, and compatibility surfaces.

## What Changes

- Move real reusable runtime primitives into `di-effect-core`:
  `di_effect_core.runtime.maps.backend`, `di_effect_core.typing.dynamic`, and
  `di_effect_core.runtime.sdk.boundary`.
- Delete the `di-effect-foundation` package and its wrapper tests.
- Replace wrapper imports with Python 3.12 stdlib imports, direct `attrs` imports, or concrete
  `di_effect_core` modules.
- Update dependency metadata so packages declare direct dependencies they import.
- Convert portability proof from wrapper-authority enforcement into retired-namespace enforcement.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: subject=retired-foundation-package-surface; reuse=extend; change=removed
  packages leave no active package, CI, IDE, MCP, requirements, or generated package-list surface;
  facet:lifecycle=implementation,validation; facet:surface=schema,mcp,docs
- `layer-direction`: subject=runtime-capability-owner-directness; reuse=extend; change=runtime
  capability ownership resolves to concrete modules directly rather than package-level compatibility
  wrappers; facet:lifecycle=implementation,validation; facet:surface=schema,docs
- `proof-baseline`: subject=python-runtime-foundation-retirement; reuse=extend; change=Python
  runtime import proof rejects the retired foundation namespace while allowing Python 3.12 stdlib
  and directly declared third-party imports; facet:lifecycle=implementation,validation;
  facet:surface=cli,schema

## Impact

- `di_effect_foundation` is no longer a valid import path.
- Any future source tree or import under `di_effect_foundation` fails governance checks.
- `di-effect-core` owns persistent map selection and dynamic typing helpers.
- Package metadata becomes more explicit because direct imports now have direct dependencies.
