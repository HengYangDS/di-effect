# Compatibility Matrix

Project-specific reference for Python 3.6-3.13 support; keep import paths stable.

| Feature                                      | Native      | Backport                                                               | When                                 |
| -------------------------------------------- | ----------- | ---------------------------------------------------------------------- | ------------------------------------ |
| Protocol                                     | 3.8+        | `typing_extensions`                                                    | Always import from typing_extensions |
| ParamSpec                                    | 3.10+       | `typing_extensions>=4.0`                                               | Decorator signatures                 |
| Literal                                      | 3.8+        | `typing_extensions`                                                    | Always import from typing_extensions |
| TYPE_CHECKING                                | 3.5.2+      | Built-in `typing`                                                      | Circular imports                     |
| cache / cached_property                      | 3.8+ / 3.9+ | Compat cache module ([SSOT Reference Map](ssot_reference_map.md))      | Always import from compat            |
| singledispatchmethod                         | 3.8+        | Compat dispatch module ([SSOT Reference Map](ssot_reference_map.md))   | Always import from compat            |
| asynccontextmanager                          | 3.7+        | Compat contextlib module ([SSOT Reference Map](ssot_reference_map.md)) | Always import from compat            |
| nullcontext                                  | 3.7+        | Compat contextlib module ([SSOT Reference Map](ssot_reference_map.md)) | Always import from compat            |
| importlib metadata                           | 3.8+        | Compat metadata module ([SSOT Reference Map](ssot_reference_map.md))   | Always import from compat            |
| importlib resources                          | 3.7+        | Compat resources module ([SSOT Reference Map](ssot_reference_map.md))  | Always import from compat            |
| graphlib                                     | 3.9+        | `graphlib_backport` dependency                                         | Keep stdlib import path              |
| `PurePath.is_relative_to`                    | 3.9+        | Compat pathlib helper ([SSOT Reference Map](ssot_reference_map.md))    | Use helper where needed              |
| `Path.unlink(missing_ok=...)`                | 3.8+        | Compat pathlib helper ([SSOT Reference Map](ssot_reference_map.md))    | Use helper where needed              |
| `str.removesuffix`                           | 3.9+        | Compat strings helper ([SSOT Reference Map](ssot_reference_map.md))    | Use helper where needed              |
| `date/datetime.fromisoformat`                | 3.7+        | Compat datetime helper ([SSOT Reference Map](ssot_reference_map.md))   | Use helper where needed              |
| `subprocess.run(..., capture_output=/text=)` | 3.7+        | Process wrapper or `PIPE` + `universal_newlines`                       | Repo Python surfaces and hooks       |
| ZoneInfo                                     | 3.9+        | Compat zoneinfo module ([SSOT Reference Map](ssot_reference_map.md))   | Always import from compat            |
| tomllib                                      | 3.11+       | Compat toml module ([SSOT Reference Map](ssot_reference_map.md))       | Always import from compat            |

Key compat entrypoints: see [SSOT Reference Map](ssot_reference_map.md).
