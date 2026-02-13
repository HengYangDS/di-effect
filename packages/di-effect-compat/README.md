# di-effect-compat

Compatibility shims (feature backports, backend adapters).

Import directly from feature modules:

- `di_effect_compat.attrs` (attrs wrapper)
- `di_effect_compat.cache` (cache/cached_property)
- `di_effect_compat.contextlib` (asynccontextmanager/nullcontext)
- `di_effect_compat.dispatch` (singledispatchmethod)
- `di_effect_compat.resources` (importlib.resources)
- `di_effect_compat.zoneinfo`
- `di_effect_compat.toml`
- `di_effect_compat.metadata`
- `di_effect_compat.map_backend`

Notes:

- `contextvars` is imported directly from the stdlib; the backport is provided via package dependencies on Python 3.6.
- `graphlib_backport` provides the stdlib `graphlib` import path on Python < 3.9.
- `immutables` is optional and enables the fastest map backend when available.
