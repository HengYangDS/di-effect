# Python Portability Matrix

Project-specific reference for Python 3.12-3.14 support; keep import paths stable.

---

## Contract

| Field     | Resolution                                                                                                                                               |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [ADR-032](../../../docs/adr/accepted/adr-032-python-portability-boundary.md), Python 3.12 epoch policy, and [SSOT Reference Map](ssot_reference_map.md). |
| Trigger   | A Python feature, backport, syntax form, or version boundary is chosen for repo-owned Python.                                                            |
| Action    | Treat this matrix as reference-only; route implementation through `di_effect_foundation` or the linked portability owner.                                |
| Evidence  | Python-portability gate, import-boundary checks, changed-scope tests, and linked policy payloads.                                                        |
| Stop      | Call-site version checks, direct backport imports outside the boundary, stale matrix entry, or appendix text overriding policy.                          |

---

| Feature                                      | Native      | Backport                                                                           | When                                       |
| -------------------------------------------- | ----------- | ---------------------------------------------------------------------------------- | ------------------------------------------ |
| Protocol                                     | 3.8+        | `typing_extensions`                                                                | Always import from typing_extensions       |
| ParamSpec                                    | 3.10+       | `typing_extensions>=4.0`                                                           | Decorator signatures                       |
| Literal                                      | 3.8+        | `typing_extensions`                                                                | Always import from typing_extensions       |
| TYPE_CHECKING                                | 3.5.2+      | Built-in `typing`                                                                  | Circular imports                           |
| cache / cached_property                      | 3.8+ / 3.9+ | Python-portability cache module ([SSOT Reference Map](ssot_reference_map.md))      | Always import through di-effect-foundation |
| singledispatchmethod                         | 3.8+        | Python-portability dispatch module ([SSOT Reference Map](ssot_reference_map.md))   | Always import through di-effect-foundation |
| asynccontextmanager                          | 3.7+        | Python-portability contextlib module ([SSOT Reference Map](ssot_reference_map.md)) | Always import through di-effect-foundation |
| nullcontext                                  | 3.7+        | Python-portability contextlib module ([SSOT Reference Map](ssot_reference_map.md)) | Always import through di-effect-foundation |
| importlib metadata                           | 3.8+        | Python-portability metadata module ([SSOT Reference Map](ssot_reference_map.md))   | Always import through di-effect-foundation |
| importlib resources                          | 3.7+        | Python-portability resources module ([SSOT Reference Map](ssot_reference_map.md))  | Always import through di-effect-foundation |
| graphlib                                     | 3.9+        | `graphlib_backport` dependency                                                     | Keep stdlib import path                    |
| `PurePath.is_relative_to`                    | 3.9+        | Python-portability pathlib helper ([SSOT Reference Map](ssot_reference_map.md))    | Use helper where needed                    |
| `Path.unlink(missing_ok=...)`                | 3.8+        | Python-portability pathlib helper ([SSOT Reference Map](ssot_reference_map.md))    | Use helper where needed                    |
| `str.removesuffix`                           | 3.9+        | Python-portability strings helper ([SSOT Reference Map](ssot_reference_map.md))    | Use helper where needed                    |
| `date/datetime.fromisoformat`                | 3.7+        | Python-portability datetime helper ([SSOT Reference Map](ssot_reference_map.md))   | Use helper where needed                    |
| `subprocess.run(..., capture_output=/text=)` | 3.7+        | Process wrapper or `PIPE` + `universal_newlines`                                   | Repo Python surfaces and hooks             |
| ZoneInfo                                     | 3.9+        | Python-portability zoneinfo module ([SSOT Reference Map](ssot_reference_map.md))   | Always import through di-effect-foundation |
| tomllib                                      | 3.11+       | Python-portability toml module ([SSOT Reference Map](ssot_reference_map.md))       | Always import through di-effect-foundation |

Key Python-portability entrypoints: see [SSOT Reference Map](ssot_reference_map.md).
