---
subject: di-effect:decision:dr-0029:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0029-mapbackend-strategy.md
---

# DR-0029 Appendix

This page holds the boundary diagram, the semantics contract and the historical performance notes of
[DR-0029](../../decisions/dr-0029-mapbackend-strategy.md). They illustrate the decision and add nothing to it.
The code owns the real selection:
[`runtime/maps/backend.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Compat["Compat"]
 direction TB
 API["Unified API"]:::core
 Fast["immutables"]:::boundary
 Slow["pyrsistent"]:::boundary
 API --> Fast
 API --> Slow
 end
 subgraph Core["di-effect-core"]
 direction TB
 Runtime["Core modules"]:::boundary
 end
 Runtime --> API
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

## MapBackend semantics contract

- `get(key, default)` returns the default when the key is missing.
- `__getitem__(key)` raises `KeyError` when the key is missing.
- `__contains__(key)` matches `get`: present gives true.
- `__iter__()` yields keys, in an order that is not guaranteed.
- `__len__()` returns the number of entries.
- `set(key, value)` returns a new backend instance, and the original is unchanged.
- `delete(key)` raises `KeyError` when the key is missing.
- `update(values)` returns a new backend instance with the given values.
- `items()` returns an iterator of key and value pairs, in an order that is not guaranteed.
- `to_dict()` returns a shallow dict copy of the backend data.

The parity assertions follow:

- Immutability: `m2 = m1.set(k, v)` does not change `m1.items()`.
- Update immutability: `m2 = m1.update({...})` does not change `m1.items()`.
- Functional equivalence: `dict(m.items())` matches by key across backends.
- Delete semantics: `delete(missing)` raises `KeyError`.

## Backend diagnostics payload

The observability hooks carry this payload per hook event. The map entry sits under `backend.map`,
and the registry and graph versions are its siblings:

| Field              | Example value |
| ------------------ | ------------- |
| `mode`             | `auto`        |
| `selected`         | `immutables`  |
| `version`          | `0.19`        |
| `registry_version` | `42`          |
| `graph_version`    | `7`           |

## Performance and test results

The measurements are historical and were not re-measured. They came from a micro performance check
in the retired compatibility runtime on a Windows workstation, single-threaded, with a map of 1,000
entries, 50,000 operations per run and 15 repeats, read as medians. In it the `immutables` map's
`set` was more than an order of magnitude faster than copying a `dict` and updating it, and the
pure-Python `pyrsistent` backend's about five times faster; the C extension was several times faster
than `pyrsistent`. The table of that check, with its environment, is in this page's edition at
`3bdc6e80e` (2026-06-09), where the page is
`docs/decisions/adr/accepted/adr-029-mapbackend-strategy/appendix.md`. The numbers vary by hardware
and environment, so they are not a current target. System-level targets are validated during
implementation.
