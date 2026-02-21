# Architecture Decision Flowchart for di-effect

**Choose the right patterns for your use case**

______________________________________________________________________

## 🎯 Quick Decision Tree

```
Start Here
    │
    ├─→ Need dependency injection?
    │   ├─→ Simple services → Use Injector + Inject[T]
    │   ├─→ Expensive objects → Use Scope.SINGLETON
    │   ├─→ Per-request instances → Use Scope.TRANSIENT
    │   ├─→ Circular dependencies → Use Lazy[T]
    │   └─→ Async dependencies → Use AsyncInjector
    │
    ├─→ Need error handling?
    │   ├─→ Simple success/failure → Use Result[E, T]
    │   ├─→ Chain operations → Use flat_map()
    │   ├─→ Transform values → Use map()
    │   └─→ Multiple operations → Railway-oriented programming
    │
    ├─→ Need context-dependent computation?
    │   ├─→ Configuration → Use Effect[Config, E, T]
    │   ├─→ Deferred execution → Use Effect.pure() or Effect()
    │   ├─→ Combine with DI → Use Computation[R, E, T]
    │   └─→ Multiple contexts → Chain Effects with flat_map()
    │
    ├─→ Building data pipeline?
    │   ├─→ Simple ETL → Use @step + pipeline()
    │   ├─→ Complex DAG → Use PipelineSpec
    │   ├─→ Parallel execution → Design independent steps
    │   ├─→ Error handling → Use Result in steps
    │   └─→ Orchestration → Export to Airflow/Dagster
    │
    ├─→ Handling data changes?
    │   ├─→ Database CDC → Use normalize_cdc_events()
    │   ├─→ Build history → Use apply_cdc_events() (zipper)
    │   ├─→ Avoid look-ahead → Use PIT table construction
    │   └─→ Real-time CDC → Use binlog connector
    │
    └─→ Production deployment?
        ├─→ Retry logic → Exponential backoff pattern
        ├─→ Logging → Structured JSON logging
        ├─→ Recovery → Checkpoint + watermark pattern
        ├─→ Testing → See TESTING_GUIDE.md
        └─→ Monitoring → Add performance metrics
```

______________________________________________________________________

## 📊 Decision Matrix by Use Case

### Use Case 1: Simple Service with Dependencies

**Scenario**: UserService needs DatabaseConnection

**Decision**:

```python
✅ Use: Injector + Inject[T]
📝 Example: examples/foundations/injector_basics.py
⏱️ Time: 10 minutes
```

**Why**:

- Simple and explicit
- Type-safe
- Easy to test with mocks

### Use Case 2: Expensive Resource (DB Connection)

**Scenario**: DatabaseConnection is expensive to create

**Decision**:

```python
✅ Use: Injector + Scope.SINGLETON
📝 Example: examples/foundations/injector_scopes.py
⏱️ Time: 15 minutes
```

**Why**:

- Single instance shared
- Performance optimization
- Resource conservation

### Use Case 3: Operation That Can Fail

**Scenario**: parse_json() can fail with invalid input

**Decision**:

```python
✅ Use: Result[E, T]
📝 Example: examples/foundations/result_basics.py
⏱️ Time: 10 minutes
```

**Why**:

- Explicit error channel
- Forces error handling
- Type-safe failure cases

### Use Case 4: Chain Multiple Fallible Operations

**Scenario**: parse → validate → transform → save

**Decision**:

```python
✅ Use: Result[E, T] with flat_map()
📝 Example: examples/foundations/result_patterns.py
⏱️ Time: 15 minutes
```

**Why**:

- Railway-oriented programming
- Stops at first failure
- Clean error propagation

### Use Case 5: Configuration-Dependent Logic

**Scenario**: API calls need different configs (dev/staging/prod)

**Decision**:

```python
✅ Use: Effect[Config, E, T]
📝 Example: examples/foundations/effect_basics.py
⏱️ Time: 15 minutes
```

**Why**:

- Deferred execution
- Same code, different contexts
- Testable with mock configs

### Use Case 6: Extract-Transform-Load Pipeline

**Scenario**: Read CSV → Transform → Write to database

**Decision**:

```python
✅ Use: @step + pipeline()
📝 Example: examples/dsl_and_pipelines/pipeline_hello_world.py
⏱️ Time: 10 minutes
```

**Why**:

- Declarative
- Automatic dependency resolution
- Parallel execution of independent steps

### Use Case 7: Avoid Look-Ahead Bias in Backtesting

**Scenario**: Quantitative strategy backtesting with financial data

**Decision**:

```python
✅ Use: CDC → PIT table construction
📝 Example: examples/cdc_and_pit/cdc_to_pit.py
⏱️ Time: 25 minutes
```

**Why**:

- Ensures data as of specific date
- Prevents future information leakage
- Critical for valid backtests

### Use Case 8: Circular Dependencies (A needs B, B needs A)

**Scenario**: ServiceA and ServiceB depend on each other

**Decision**:

```python
✅ Use: Lazy[T]
📝 Example: examples/foundations/lazy_dependencies.py
⏱️ Time: 20 minutes
```

**Why**:

- Breaks initialization cycle
- Deferred resolution
- Maintains type safety

### Use Case 9: Production Deployment with Retries

**Scenario**: API calls fail intermittently, need retry logic

**Decision**:

```python
✅ Use: Retry with exponential backoff
📝 Example: ../examples/notebooks/quickstart/production_patterns.ipynb
⏱️ Time: 45 minutes
```

**Why**:

- Handles transient failures
- Exponential backoff prevents thundering herd
- Production-tested pattern

### Use Case 10: Multi-Source Data Integration

**Scenario**: Combine data from MySQL, Redis, and S3

**Decision**:

```python
✅ Use: Multi-source fusion pipeline
📝 Example: examples/data_fusion/multi_source_fusion.py
⏱️ Time: 30 minutes
```

**Why**:

- Handles heterogeneous sources
- Type-safe integration
- Parallel data fetching

______________________________________________________________________

## 🔀 Pattern Combination Guide

### Combination 1: DI + Result

**When**: Service methods that can fail

```python
class UserService:
    def __init__(self, db: Inject[Database]):
        self.db = db

    def get_user(self, user_id: int) -> Result[str, User]:
        # Implementation
        pass
```

**Benefits**:

- Testable with mock DB
- Explicit error handling
- Type-safe failures

### Combination 2: Result + Effect

**When**: Context-dependent operations that can fail

```python
def fetch_data(symbol: str) -> Effect[Config, str, dict]:
    def _fetch(ctx: Config) -> Result[str, dict]:
        # Use ctx.api_key, can return Failure
        pass
    return Effect(_fetch)
```

**Benefits**:

- Configuration flexibility
- Explicit error channel
- Deferred execution

### Combination 3: DI + Pipeline

**When**: Building data pipelines with DI services

```python
@step
def extract(repo: Inject[DataRepository]) -> list:
    return repo.fetch_all()

@step
def transform(data: list) -> list:
    return [process(item) for item in data]
```

**Benefits**:

- Services injected into steps
- Declarative pipeline
- Easy to test

### Combination 4: Pipeline + Result

**When**: Pipeline steps can fail

```python
@step
def validate_data(data: list) -> Result[str, list]:
    if not data:
        return Failure(error="No data")
    return Success(value=data)
```

**Benefits**:

- Explicit error handling in pipeline
- Pipeline stops on first failure
- Clear error messages

### Combination 5: CDC + Pipeline + PIT

**When**: Building quantitative data platform

```python
pipeline("quant_daily")
    .steps(
        extract_cdc_events,
        normalize_events,
        apply_to_pit_table,
        compute_factors,
        load_to_warehouse
    )
    .build()
```

**Benefits**:

- Complete E2E workflow
- Look-ahead bias prevention
- Production-ready pipeline

______________________________________________________________________

## 🎯 Performance vs Simplicity Trade-offs

### Trade-off 1: SINGLETON vs TRANSIENT

| Factor            | SINGLETON                 | TRANSIENT                     |
| ----------------- | ------------------------- | ----------------------------- |
| **Performance**   | ✅ Faster (reuse)         | ⚠️ Slower (create each time)  |
| **Memory**        | ✅ Less (single instance) | ⚠️ More (multiple instances)  |
| **Thread Safety** | ⚠️ Needs consideration    | ✅ No shared state            |
| **Testing**       | ⚠️ Harder (shared state)  | ✅ Easier (isolated)          |
| **Use When**      | DB connections, config    | Request handlers, calculators |

**Recommendation**: Default to SINGLETON for expensive objects, TRANSIENT otherwise

### Trade-off 2: Result vs Exceptions

| Factor              | Result[E,T]              | Exceptions                    |
| ------------------- | ------------------------ | ----------------------------- |
| **Explicitness**    | ✅ Visible in type       | ❌ Hidden in implementation   |
| **Forced Handling** | ✅ Compiler enforces     | ❌ Optional catch             |
| **Composition**     | ✅ map/flat_map          | ⚠️ Try/catch nesting          |
| **Performance**     | ✅ No stack unwinding    | ⚠️ Expensive for flow control |
| **Learning Curve**  | ⚠️ Requires FP knowledge | ✅ Familiar to most           |
| **Use When**        | Business errors          | Platform failures             |

**Recommendation**: Use Result[E,T] for expected errors, exceptions for unexpected failures

### Trade-off 3: Effect vs Direct Execution

| Factor          | Effect[R,E,T]           | Direct Execution           |
| --------------- | ----------------------- | -------------------------- |
| **Testability** | ✅ Easy (mock context)  | ⚠️ Harder                  |
| **Flexibility** | ✅ Multiple contexts    | ❌ Single execution path   |
| **Simplicity**  | ⚠️ More complex         | ✅ Straightforward         |
| **Performance** | ⚠️ Lambda overhead      | ✅ Direct call             |
| **Use When**    | Need config flexibility | Simple, one-off operations |

**Recommendation**: Use Effect when you need context flexibility, direct execution for simple cases

### Trade-off 4: Pipeline DSL vs Imperative Code

| Factor              | Pipeline DSL         | Imperative Code    |
| ------------------- | -------------------- | ------------------ |
| **Readability**     | ✅ Declarative       | ⚠️ Procedural      |
| **Parallelization** | ✅ Automatic         | ❌ Manual          |
| **Debugging**       | ⚠️ Abstraction layer | ✅ Direct          |
| **Orchestration**   | ✅ Export to Airflow | ❌ Rewrite needed  |
| **Learning Curve**  | ⚠️ DSL to learn      | ✅ Standard Python |
| **Use When**        | Complex DAGs         | Simple scripts     |

**Recommendation**: Use Pipeline DSL for workflows needing orchestration, imperative for scripts

______________________________________________________________________

## 📐 Scaling Considerations

### Small Project (\<10 services)

**Recommended**:

- ✅ Injector + Inject[T]
- ✅ Result[E,T] for errors
- ✅ Simple pipelines with @step

**Avoid**:

- ❌ Over-engineering with Effect everywhere
- ❌ Complex pipeline DSL for simple ETL
- ❌ Lazy[T] unless circular dependencies exist

### Medium Project (10-50 services)

**Add**:

- ✅ Scope management (SINGLETON/TRANSIENT)
- ✅ Effect[R,E,T] for configuration flexibility
- ✅ PipelineSpec for orchestration
- ✅ Checkpoint pattern for reliability

**Patterns**:

- Provider pattern for factory functions
- Railway-oriented programming for business logic
- Multi-step pipelines with dependencies

### Large Project (50-200 services)

**Add**:

- ✅ AsyncInjector for async dependencies
- ✅ Lazy[T] for circular dependency resolution
- ✅ CDC/PIT for data consistency
- ✅ DataHub integration for lineage
- ✅ Production patterns (retry, monitoring, etc.)

**Patterns**:

- Modular service organization
- Protocol-based abstractions
- Comprehensive error handling
- Full observability stack

### Enterprise (200+ services)

**Add**:

- ✅ Complete governance (quality + lineage + compliance)
- ✅ Multi-team coordination patterns
- ✅ Advanced monitoring and alerting
- ✅ Disaster recovery patterns
- ✅ Cost optimization strategies

**Patterns**:

- Service mesh integration
- Multi-region deployment
- Advanced security patterns
- Comprehensive testing pyramid

______________________________________________________________________

## 🔍 Anti-Patterns to Avoid

### ❌ Anti-Pattern 1: Global Injector

**Bad**:

```python
# Global singleton injector
GLOBAL_INJECTOR = Injector()

def some_function():
    service = GLOBAL_INJECTOR.resolve(MyService)
```

**Why Bad**:

- Hidden dependency
- Hard to test
- Couples code to global state

**Better**:

```python
def some_function(service: Inject[MyService]):
    # Explicit dependency
    pass
```

### ❌ Anti-Pattern 2: Result for Platform Errors

**Bad**:

```python
def read_file(path: str) -> Result[str, str]:
    try:
        return Success(value=Path(path).read_text())
    except FileNotFoundError:
        return Failure(error="File not found")  # Wrong!
```

**Why Bad**:

- FileNotFoundError is a platform error, not business error
- Obscures real problem
- Should propagate to caller

**Better**:

```python
def read_file(path: str) -> str:
    # Let FileNotFoundError propagate
    return Path(path).read_text()
```

### ❌ Anti-Pattern 3: Overusing Lazy[T]

**Bad**:

```python
class Service:
    def __init__(
        self,
        db: Inject[Lazy[Database]],
        cache: Inject[Lazy[Cache]],
        logger: Inject[Lazy[Logger]]  # All lazy!
    ):
        pass
```

**Why Bad**:

- Adds unnecessary indirection
- Performance overhead
- Complicates code

**Better**:

```python
class Service:
    def __init__(
        self,
        db: Inject[Database],
        cache: Inject[Cache],
        logger: Inject[Logger]
    ):
        pass
```

Only use Lazy[T] for breaking circular dependencies.

### ❌ Anti-Pattern 4: Exception-Based Flow Control

**Bad**:

```python
try:
    user = get_user(123)
    # ... 50 lines of logic ...
except UserNotFoundError:
    user = create_default_user()
```

**Why Bad**:

- Exceptions for control flow (not errors)
- Hard to follow logic
- Performance overhead

**Better**:

```python
result = get_user(123)
user = result.value if result.is_success() else create_default_user()
```

### ❌ Anti-Pattern 5: Monolithic Pipeline Steps

**Bad**:

```python
@step
def giant_transformation(data: list) -> list:
    # 500 lines of transformation logic
    # Multiple responsibilities
    # Hard to test
    pass
```

**Why Bad**:

- Violates SRP
- Hard to test
- Can't reuse parts

**Better**:

```python
@step
def parse_data(data: list) -> list:
    pass

@step
def validate_data(data: list) -> list:
    pass

@step
def enrich_data(data: list) -> list:
    pass
```

______________________________________________________________________

## ✅ Decision Checklist

Before choosing a pattern, ask:

### Dependency Injection

- [ ] Do I need to swap implementations (e.g., testing)?
- [ ] Is the dependency expensive to create?
- [ ] Do I have circular dependencies?
- [ ] Do I need async resolution?

### Error Handling

- [ ] Is this error expected (business logic)?
- [ ] Do I need to chain multiple operations?
- [ ] Should the compiler force error handling?
- [ ] Is this a platform error (file I/O, network)?

### Context Management

- [ ] Does behavior change with configuration?
- [ ] Do I need to defer execution?
- [ ] Will I run with multiple contexts (dev/prod)?
- [ ] Do I need to compose multiple context-dependent operations?

### Pipelines

- [ ] Is this a multi-step transformation?
- [ ] Can steps run in parallel?
- [ ] Do I need orchestration (Airflow)?
- [ ] Are there data dependencies between steps?

### CDC/PIT

- [ ] Am I building a quantitative platform?
- [ ] Do I need historical data consistency?
- [ ] Must I avoid look-ahead bias?
- [ ] Am I tracking data changes over time?

______________________________________________________________________

## 🎓 Learning Path by Decision Type

### If you need DI → Start here:

1. `examples/foundations/injector_basics.py`
1. `../examples/notebooks/quickstart/hello_di.ipynb`
1. `examples/foundations/injector_scopes.py`

### If you need error handling → Start here:

1. `examples/foundations/result_basics.py`
1. `../examples/notebooks/quickstart/result_patterns.ipynb`
1. `examples/foundations/result_patterns.py`

### If you need pipelines → Start here:

1. `examples/dsl_and_pipelines/pipeline_hello_world.py`
1. `../examples/notebooks/quickstart/first_pipeline.ipynb`
1. `examples/dsl_and_pipelines/pipeline_steps.py`

### If you need CDC/PIT → Start here:

1. Read glossary in `examples/README.md`
1. `examples/cdc_and_pit/cdc_to_pit.py`
1. `examples/quant_scenarios/daily_factor_pipeline.py`

### If you need production patterns → Start here:

1. `../examples/notebooks/quickstart/production_patterns.ipynb`
1. `docs/TESTING_GUIDE.md`
1. `examples/advanced_production/monitoring.py`

______________________________________________________________________

## 📚 Further Reading

- **Quick Reference**: `examples/QUICK_REFERENCE.md`
- **Examples Index**: `examples/INDEX.md`
- **Migration Guide**: `docs/MIGRATION_GUIDE.md`
- **Testing Guide**: `docs/TESTING_GUIDE.md`
- **Contributing**: `examples/CONTRIBUTING.md`

**Last Updated**: 2026-02-21
**Purpose**: Help developers choose the right pattern for their use case
**Audience**: All levels (beginner to expert)
