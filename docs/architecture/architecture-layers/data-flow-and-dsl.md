# Data Flow and Architecture Layers DSL

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Architecture Layers and Concurrency](../architecture-layers.md)
- **Back**: [Architecture Layers and Concurrency](../architecture-layers.md)

## Data Flow

> **Section Goal**: Show the full data flow for registration, execution, and async resolution.

### Dependency registration flow

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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
1. **Version management**: increment on each registration for plan invalidation
1. **Graph sync**: registration updates the dependency graph immediately

**Key takeaway**: Registration takes effect immediately.

#### Execution flow - not compiled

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
1. **Return**: `Result[Exception, User]` (ADR-004)

Note: `RedisCache` is illustrative; any Redis-protocol engine (for example, Dragonfly) works when
you stay within core Redis commands.

#### Execution flow - compiled, ADR-013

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
   [Benchmark Guide](../../guides/perf/benchmarks.md)

#### Async execution flow - ADR-010

**User call**: `result = await async_injector.run(async_handler, user_id=1)`

1. **AsyncInjector.resolve_all** (concurrent)

- `asyncio.gather` runs in parallel:
- `await resolve(Database)`: Scope write lock -> `await factory()` -> `<PostgresDB>`
- `await resolve(Cache)`: `await factory()` -> `<RedisCache>`
- Benefit: targeted speedup via I/O overlap (see [Benchmark Guide](../../guides/perf/benchmarks.md))

1. **Execute**: `await async_handler(db=<PostgresDB>, cache=<RedisCache>, user_id=1)`
1. **Return**: `Result[Exception, User]`

______________________________________________________________________

## Architecture Layers and DSL

- **Document Series**: 01 Architecture (Part 1/2)
- **Previous**: [Examples and FAQ](../framework-overview.md#examples-and-faq)
- **Next**: [Module Dependencies and Extensions](module-dependencies-and-extensions.md#module-dependencies-and-extensions)
- **Reading Time**: 25 minutes

### Section Index

This document is split into focused sections:

- This Document Covers
- Target Audience
- Prerequisites
- Document Notes
- Architecture Overview
- Five-Layer Architecture - User View, Three
  Segments
- Concurrency Model
- Core Components
- Data Flow
- Next Steps

For cross-links and navigation, use the section index above.
