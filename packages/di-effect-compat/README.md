# di-effect-compat

Compatibility shims for di-effect (Python 3.6+). This package is the
compatibility boundary for runtime backports and backend selection. Runtime
backport modules are stdlib-first and fall back to backports when the stdlib is
missing or lacks required behavior. Capability modules export a stable symbol
set rather than full stdlib module mirrors. Wrappers/adapters live in `attrs`
and `map_backend`.

Import directly from capability modules (the package root exports nothing):

- `di_effect_compat.attrs`: attrs wrappers with a Generic+slots guard; exports
  `define`, `frozen`, `mutable`, `field`, `evolve`, `asdict`, and `has`.
- `di_effect_compat.cache`: `cache` and `cached_property`.
- `di_effect_compat.contextlib`: `asynccontextmanager` and `nullcontext`.
- `di_effect_compat.dispatch`: `singledispatchmethod`.
- `di_effect_compat.resources`: `importlib.resources` and `files`.
- `di_effect_compat.metadata`: `importlib.metadata`, `entry_points`,
  `PackageNotFoundError` (parameter-capable fallback).
- `di_effect_compat.zoneinfo`: `ZoneInfo` and `available_timezones`.
- `di_effect_compat.toml`: `tomllib`.
- `di_effect_compat.map_backend`: persistent map backend selection
  (`MapBackend`, `map_backend`, `map_backend_info`).

Notes:

- `contextvars` and `graphlib` use the stdlib import path; their backport
  packages provide those modules on older Python and are not wrapped here.
- `immutables` is optional and enables the fastest map backend when available.
- IDE warnings about missing optional packages are resolved by installing extras
  in the active interpreter.
