# 5. Data Flow

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_LAYERS_DSL.md](../01_LAYERS_DSL.md)

> **Section Goal**: Show the full data flow for registration, execution, and async resolution.

### 5.1 Dependency registration flow

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 A["register"] --> B["Registry"]
 B --> C["Graph"]
 C --> D["Version++"]
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class A,B layer1
 class C,D layer2
```

#### Diagram highlights (continued)

1. **Simple registration flow**: register -> Registry -> Graph -> version, 4 steps
2. **Version management**: increment on each registration for plan invalidation
3. **Graph sync**: registration updates the dependency graph immediately

**Key takeaway**: Registration takes effect immediately.

### 5.2 Execution flow - not compiled

**User call**: `result = injector.run(handler, user_id=1)`

1. **Computation.dep** (lazy)

- `inspect.signature(handler)`
- Extract `{'db': Database, 'cache': Cache}`
- `cached_property` caches the result

1. **Injector.resolve_all**

- `resolve(Database)`: cycle check -> registration check -> SINGLETON cache -> `factory()` ->
  `<PostgresDB>`
- `resolve(Cache)`: `factory()` -> `<RedisCache>`

1. **Execute**: `handler(db=<PostgresDB>, cache=<RedisCache>, user_id=1)`
2. **Return**: `Result[Exception, User]` (ADR-004)

Note: `RedisCache` is illustrative; any Redis-protocol engine (for example, Dragonfly) works when
you stay within core Redis commands.

### 5.3 Execution flow - compiled, ADR-013

**User call**: `result = injector.run(handler, user_id=1)` (3rd+ call)

1. **Check compiled cache**

- `comp_key = _comp_key(handler)`
- `entry = _plan_cache.get(comp_key)` -> hit
- `entry.plan.is_valid(registry_version, graph_version)?` -> yes (version match)

1. **ExecutionPlan.run**

- Resolve precompiled deps via cached `DepKey` + `Registration`
- Resolve lazy deps via `Lazy[T]` wrappers
- Resolve dynamic deps via normal Injector path
- Apply overrides and run the computation

1. **Return**: `Result[Exception, User]` - avoid reflection; speedup targets in
   `guides/perf/01_BENCHMARKS.md`

### 5.4 Async execution flow - ADR-010

**User call**: `result = await async_injector.run(async_handler, user_id=1)`

1. **AsyncInjector.resolve_all** (concurrent)

- `asyncio.gather` runs in parallel:
- `await resolve(Database)`: Scope write lock -> `await factory()` -> `<PostgresDB>`
- `await resolve(Cache)`: `await factory()` -> `<RedisCache>`
- Benefit: targeted speedup via I/O overlap (see `guides/perf/01_BENCHMARKS.md`)

1. **Execute**: `await async_handler(db=<PostgresDB>, cache=<RedisCache>, user_id=1)`
2. **Return**: `Result[Exception, User]`

---
