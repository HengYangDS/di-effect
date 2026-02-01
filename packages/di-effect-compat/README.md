# di-effect-compat

Compatibility shims (feature backports, backend adapters, constants).

Import directly from feature modules:
- `di_effect_compat.patches` (attrs wrapper + cache/cached_property + asynccontextmanager/nullcontext +
  singledispatchmethod + importlib.resources + zoneinfo + tomllib)
- `di_effect_compat.metadata`
- `di_effect_compat.map_backend`
- `di_effect_compat.constants`

Notes:
- `graphlib_backport` provides the stdlib `graphlib` import path on Python < 3.9.
- `immutables` is optional and enables the fastest map backend when available.
