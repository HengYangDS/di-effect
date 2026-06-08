# Python Portability Matrix

Project-specific reference for Python 3.12-3.14 support.

---

## Contract

| Field     | Resolution                                                                                                                                                         |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Authority | [ADR-032](../../../docs/decisions/adr/accepted/adr-032-python-portability-boundary.md), Python 3.12 epoch policy, and [SSOT Reference Map](ssot-reference-map.md). |
| Trigger   | A Python feature, dependency, syntax form, or version boundary is chosen for repo-owned Python.                                                                    |
| Action    | Use this reference-only matrix to choose Python 3.12 stdlib APIs directly and declare third-party dependencies in the importing package.                           |
| Evidence  | Retired-namespace guard, import-boundary checks, package dependency checks, and changed-scope tests.                                                               |
| Stop      | `di_effect_foundation` imports, local stdlib wrappers, direct backport imports, stale matrix entries, or reference text overriding policy.                         |

---

| Feature                                      | Canonical Form                                 | When                                      |
| -------------------------------------------- | ---------------------------------------------- | ----------------------------------------- |
| Protocol                                     | `typing.Protocol`                              | Runtime-visible protocol contracts        |
| ParamSpec                                    | `typing.ParamSpec`                             | Decorator signatures                      |
| Literal                                      | `typing.Literal`                               | Runtime-visible literal contracts         |
| TYPE_CHECKING                                | `typing.TYPE_CHECKING`                         | Circular imports                          |
| cache / cached_property                      | `functools.cache`, `functools.cached_property` | General cache helpers                     |
| singledispatchmethod                         | `functools.singledispatchmethod`               | Dispatch method definitions               |
| asynccontextmanager / nullcontext            | `contextlib`                                   | Context manager helpers                   |
| importlib metadata                           | `importlib.metadata`                           | Package metadata lookup                   |
| importlib resources                          | `importlib.resources`                          | Resource lookup                           |
| graphlib                                     | `graphlib`                                     | Topological sorting                       |
| `PurePath.is_relative_to`                    | `path.is_relative_to(...)`                     | Path containment checks                   |
| `Path.unlink(missing_ok=...)`                | `path.unlink(missing_ok=True)`                 | Optional file removal                     |
| `str.removesuffix` / `str.removeprefix`      | native string methods                          | Prefix/suffix normalization               |
| `date/datetime.fromisoformat`                | `datetime.date` / `datetime.datetime`          | ISO date and timestamp parsing            |
| `subprocess.run(..., capture_output=/text=)` | Process wrapper or direct stdlib by context    | Repo Python surfaces and hooks            |
| ZoneInfo                                     | `zoneinfo`                                     | Time zone data                            |
| tomllib                                      | `tomllib`                                      | TOML parsing inside canonical TOML loader |

The `di_effect_foundation` namespace is retired and must not be reintroduced.
