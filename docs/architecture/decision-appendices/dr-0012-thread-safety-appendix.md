---
subject: di-effect:decision:dr-0012:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0012-thread-safety.md
---

# DR-0012 Appendix

This page holds the boundary diagram of [DR-0012](../../decisions/dr-0012-thread-safety.md). It illustrates the
decision and adds nothing to it. The code owns the real types: `ThreadSafeInjector` in
[`injector/variants/threading.py`](../../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py)
and the locks in
[`scope/manager.py`](../../../packages/di-effect-core/src/di_effect_core/scope/manager.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Injector["Injector"]:::core
 ThreadSafe["ThreadSafeInjector"]:::core
 Scope["Scope store"]:::core
 ThreadSafe --> Scope
 Injector --> Scope
 end
 subgraph User["User layer"]
 direction TB
 Threads["Threads"]:::user
 Single["Single-thread apps"]:::user
 end
 Threads --> ThreadSafe
 Single --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

## Scope write path

Illustrative only. The kept write path is `get_or_create_singleton` and `get_or_create_scoped` in
[`scope/sync_ops.py`](../../../packages/di-effect-core/src/di_effect_core/scope/sync_ops.py): an
unlocked read first, then a re-check under the Scope lock, then the create and the persistent `set`.
These sketches keep the record's shape; the kept code has no `ScopeStore` or
`ThreadSafeInjector.resolve` of this form.

The scope read path, as a sketch:

```python
def read(singletons, key):
    return singletons.get(key)
```

The scope write path, as a sketch:

```python
def get_or_create(singletons, key, factory, lock):
    cached = singletons.get(key)
    if cached is not None:
        return cached
    with lock:
        cached = singletons.get(key)
        if cached is not None:
            return cached
        instance = factory()
        singletons = singletons.set(key, instance)
        return instance
```

Notes:

- The lock is held only on writes; reads stay lock-free.
- This pattern relies on the persistent map semantics of
  [DR-0029](../../decisions/dr-0029-mapbackend-strategy.md).
