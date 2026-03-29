# di-effect Examples - Quick Reference Card

---

## Fast lookup for common patterns and concepts

---

## 🚀 Quick Start Commands

```bash
# Run your first example
python -m examples.foundations.injector_basics

# Run complete quantitative pipeline
python -m examples.quant_scenarios.daily_factor_pipeline

# Run all foundation examples in order
cd examples/foundations
for f in injector_basics injector_dependencies result_basics result_patterns \
         effect_basics effect_patterns computation_basics; do
    python -m examples.foundations.$f
done
```

---

## 📖 Core Concepts at a Glance

### Dependency Injection

```python
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject


class Database:
    pass


class UserService:
    def __init__(self, db: Inject[Database]):
        self.db = db


injector = Injector()
injector.register(Database)
injector.register(UserService)
service = injector.resolve(UserService)  # Automatic wiring!
```

**Key Points**:

- Use `Inject[T]` for automatic dependency resolution
- Register all dependencies before resolving
- Supports SINGLETON and TRANSIENT scopes

**See**: [`foundations/injector_basics.py`](foundations/injector_basics.py)

### Result Type (Error Handling)

```python
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success, Failure


def divide(a: float, b: float) -> Result[str, float]:
    if b == 0:
        return Failure(error="Division by zero")
    return Success(value=a / b)


result = divide(10, 2)
if result.is_success():
    result.value  # 5.0
else:
    result.error
```

**Key Points**:

- `Result[E, T]` makes errors explicit (no hidden exceptions)
- `Success(value)` for successful operations
- `Failure(error)` for business errors
- Chain with `.map()` and `.flat_map()`

**See**: [`foundations/result_basics.py`](foundations/result_basics.py),
[`foundations/result_patterns.py`](foundations/result_patterns.py)

### Effect Type (Context + Result)

```python
from di_effect_core.runtime.effect import Effect


class Config:
    def __init__(self, api_key: str):
        self.api_key = api_key


def get_api_key() -> Effect[Config, str, str]:
    return Effect(lambda ctx: Success(value=ctx.api_key))


config = Config(api_key="secret123")
result = get_api_key().run(config)
result.value  # "secret123"
```

**Key Points**:

- `Effect[R, E, T]` = Reader monad + Result monad
- R = Context required, E = Error type, T = Success type
- Deferred computation until `.run(context)`
- Chain with `.flat_map()`, combine with `.zip()`

**See**: [`foundations/effect_basics.py`](foundations/effect_basics.py),
[`foundations/effect_patterns.py`](foundations/effect_patterns.py)

### Pipeline DSL

```python
from di_effect_data.pipeline.steps import step, pipeline
import di_effect_data.runtime as runtime


@step
def extract_data(source: str) -> list:
    return [1, 2, 3]


@step
def transform_data(data: list) -> list:
    return [x * 2 for x in data]


spec = pipeline("my_pipeline").steps(extract_data, transform_data).build()
result = runtime.run(spec, source="data.csv")
```

**Key Points**:

- `@step` decorator for pipeline functions
- Automatic dependency resolution from type signatures
- Parallel execution of independent steps
- Declarative specification (Spec/Plan/Runner)

**See**: [`dsl_and_pipelines/pipeline.py`](dsl_and_pipelines/pipeline.py),
[`notebooks/quickstart/first_pipeline.ipynb`](notebooks/quickstart/first_pipeline.ipynb)

---

## 🎯 Common Patterns

### Pattern 1: Retry with Backoff

```python
def retry_with_backoff(func, max_attempts=3, base_delay=1.0):
    for attempt in range(1, max_attempts + 1):
        try:
            return Success(value=func())
        except Exception as e:
            if attempt < max_attempts:
                delay = base_delay * (2 ** (attempt - 1))
                time.sleep(delay)
    return Failure(error="Max retries exceeded")
```

**See**:
[`notebooks/quickstart/production_patterns.ipynb`](notebooks/quickstart/production_patterns.ipynb)

### Pattern 2: Checkpoint & Recovery

```python
from di_effect_data.checkpoints import FileCheckpointStore

store = FileCheckpointStore("var/data/examples/checkpoints")

# Save progress
store.save("my_pipeline", {"processed": 100, "last_id": "abc123"})

# Resume after crash
checkpoint = store.load("my_pipeline")
if checkpoint:
    start_from = checkpoint["last_id"]
```

**See**: [`quant_scenarios/daily_factor_pipeline.py`](quant_scenarios/daily_factor_pipeline.py),
[`notebooks/quickstart/production_patterns.ipynb`](notebooks/quickstart/production_patterns.ipynb)

### Pattern 3: CDC to PIT Conversion

```python
from di_effect_data.cdc.events import normalize_cdc_events
from di_effect_data.cdc.zipper import apply_cdc_events

# Normalize CDC events
cdc_events = normalize_cdc_events(raw_events, pk_cols=["symbol"])

# Apply to build zipper (SCD2)
zipper_state = apply_cdc_events(
    current_state=[], cdc_events=cdc_events, pk_cols=["symbol"]
)
```

**See**: [`cdc_and_pit/cdc_to_pit.py`](cdc_and_pit/cdc_to_pit.py),
[`quant_scenarios/daily_factor_pipeline.py`](quant_scenarios/daily_factor_pipeline.py)

### Pattern 4: Structured Logging

```python
import json
import sys
from datetime import datetime


def log(level, message, **context):
    entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "level": level,
        "message": message,
        **context,
    }
    sys.stdout.write(json.dumps(entry) + "\n")


log("INFO", "Pipeline started", trade_date="2026-01-02", rows=1000)
```

**See**:
[`notebooks/quickstart/production_patterns.ipynb`](notebooks/quickstart/production_patterns.ipynb)

---

## 🔧 Troubleshooting

### Error: Missing Dependency

```text
❌ Cannot resolve UserService: dependency Database not found
```

**Solution**: Register all dependencies before resolving

```python
injector.register(Database)  # Add this!
injector.register(UserService)
```

### Error: Circular Dependency

```text
❌ Circular dependency detected: A → B → A
```

**Solution**: Use `Lazy[T]` to break the cycle

```python
from di_effect_core.runtime.lazy import Lazy


class A:
    def __init__(self, b: Inject[Lazy[B]]):
        self.b = b
```

**See**: [`foundations/lazy_dependencies.py`](foundations/lazy_dependencies.py),
[`notebooks/quickstart/hello_di.ipynb`](notebooks/quickstart/hello_di.ipynb)

### Error: Type Mismatch

```text
❌ Type annotation mismatch: expected Database, got str
```

**Solution**: Fix type annotation in `Inject[T]`

```python
# Wrong
def __init__(self, db: Inject[str]) -> None: ...


# Correct
def __init__(self, db: Inject[Database]) -> None: ...
```

---

## 📊 Performance Tips

### Tip 1: Use SINGLETON for Expensive Objects

```python
from di_effect_core.registry.scope import Scope

injector.register(DatabaseConnection, scope=Scope.SINGLETON)
# Created once, reused everywhere
```

**See**: [`foundations/injector_scopes.py`](foundations/injector_scopes.py)

### Tip 2: Parallel Pipeline Steps

```python
@step
def fetch_data_a() -> dict:  # Runs in parallel
    return {...}


@step
def fetch_data_b() -> dict:  # Runs in parallel
    return {...}


@step
def combine(a: dict, b: dict) -> dict:  # Waits for both
    return {**a, **b}
```

**See**:
[`notebooks/quickstart/first_pipeline.ipynb`](notebooks/quickstart/first_pipeline.ipynb)

### Tip 3: Lazy Evaluation with Effect

```python
# Effect doesn't execute until .run()
effect = fetch_expensive_data().flat_map(process_data).flat_map(save_results)

# Only executes when needed
result = effect.run(context)
```

**See**: [`foundations/effect_patterns.py`](foundations/effect_patterns.py)

---

## 🗺️ Learning Path

### Beginner (2-3 hours)

1. [`foundations/injector_basics.py`](foundations/injector_basics.py) - DI fundamentals
1. [`foundations/result_basics.py`](foundations/result_basics.py) - Error handling
1. [`foundations/effect_basics.py`](foundations/effect_basics.py) - Context-aware computation
1. [`notebooks/quickstart/hello_di.ipynb`](notebooks/quickstart/hello_di.ipynb) - Interactive DI

### Intermediate (4-5 hours)

1. [`foundations/result_patterns.py`](foundations/result_patterns.py) - Composition patterns
1. [`foundations/effect_patterns.py`](foundations/effect_patterns.py) - Effect chains
1. [`dsl_and_pipelines/pipeline.py`](dsl_and_pipelines/pipeline.py) - Pipeline DSL
1. [`notebooks/quickstart/first_pipeline.ipynb`](notebooks/quickstart/first_pipeline.ipynb) - Build pipelines

### Advanced (5-6 hours)

1. [`cdc_and_pit/cdc_to_pit.py`](cdc_and_pit/cdc_to_pit.py) - CDC/PIT concepts
1. [`quant_scenarios/daily_factor_pipeline.py`](quant_scenarios/daily_factor_pipeline.py) - Real E2E pipeline
1. [`notebooks/quickstart/production_patterns.ipynb`](notebooks/quickstart/production_patterns.ipynb) - Production patterns
1. [`governance_and_quality/quality_lineage.py`](governance_and_quality/quality_lineage.py) - Quality + lineage

**Total**: ~12-15 hours for mastery

---

## 📚 Glossary

| Term              | Meaning                                                          |
| ----------------- | ---------------------------------------------------------------- |
| **DI**            | Dependency Injection - objects receive dependencies from outside |
| **Result[E,T]**   | Type representing either error E or success value T              |
| **Effect[R,E,T]** | Context-dependent computation (R=context, E=error, T=value)      |
| **CDC**           | Change Data Capture - track database changes as events           |
| **PIT**           | Point-in-Time - historical data snapshot at specific moment      |
| **Zipper**        | SCD Type 2 table tracking all historical versions                |
| **Pipeline**      | Declarative data transformation workflow                         |

**Full glossary**: See [`examples/README.md`](README.md) section "📖 Glossary"

---

## 🔗 Key Files Reference

| Topic         | File                                                                                               | Lines | Level        |
| ------------- | -------------------------------------------------------------------------------------------------- | ----- | ------------ |
| DI Basics     | [`foundations/injector_basics.py`](foundations/injector_basics.py)                                 | ~100  | Beginner     |
| Result Basics | [`foundations/result_basics.py`](foundations/result_basics.py)                                     | ~120  | Beginner     |
| Effect Basics | [`foundations/effect_basics.py`](foundations/effect_basics.py)                                     | ~170  | Beginner     |
| Pipeline DSL  | [`dsl_and_pipelines/pipeline.py`](dsl_and_pipelines/pipeline.py)                                   | ~150  | Intermediate |
| CDC/PIT       | [`cdc_and_pit/cdc_to_pit.py`](cdc_and_pit/cdc_to_pit.py)                                           | ~300  | Intermediate |
| Quant E2E     | [`quant_scenarios/daily_factor_pipeline.py`](quant_scenarios/daily_factor_pipeline.py)             | ~1940 | Advanced     |
| Production    | [`notebooks/quickstart/production_patterns.ipynb`](notebooks/quickstart/production_patterns.ipynb) | ~485  | Advanced     |

---

## 🆘 Getting Help

1. **Check error section**: See "🔧 Troubleshooting" above
1. **Run examples**: All examples are runnable with `python -m examples.path.to.file`
1. **Read docstrings**: Each file has detailed module and function documentation
1. **Try notebooks**: Interactive learning at [examples/notebooks/README.md](notebooks/README.md)
1. **Review ADRs**: Architecture decisions at [`docs/adr/adr-index.md`](../docs/adr/adr-index.md)

---

## 🎯 Next Steps After This Reference

1. Run `python -m examples.foundations.injector_basics`
1. Work through notebooks
   [`hello_di.ipynb`](notebooks/quickstart/hello_di.ipynb) →
   [`production_patterns.ipynb`](notebooks/quickstart/production_patterns.ipynb)

1. Study
   [`daily_factor_pipeline.py`](quant_scenarios/daily_factor_pipeline.py)
   for complete E2E example

1. Read full documentation at [`examples/README.md`](README.md)

**Last Updated**: 2026-02-21

**Version**: 1.0

**Coverage**: 39 examples, 4 notebooks, ~9400+ lines
