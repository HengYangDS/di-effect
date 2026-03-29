# Foundations Examples

---

## Core di-effect concepts in optimal learning order.

---

## Learning Path

Work through these examples in 4 phases:

### Phase 1: Dependency Injection (5 examples)

1. **[`injector_basics.py`](injector_basics.py)** - Your first DI example *Learn: Service registration, Inject[T],
   resolution*

1. **[`injector_dependencies.py`](injector_dependencies.py)** - Dependency graph construction *Learn: Dependency chains,
   auto-wiring, graph resolution*

1. **[`injector_providers.py`](injector_providers.py)** - Provider pattern with factory functions *Learn:
   register(factory=...), provider functions, lazy initialization*

1. **[`injector_scopes.py`](injector_scopes.py)** - Service lifecycle management *Learn: SINGLETON vs TRANSIENT scopes*
1. **[`injector_async.py`](injector_async.py)** - Concurrent dependency resolution *Learn: AsyncInjector, parallel
   execution*

### Phase 2: Error Handling (2 examples)

1. **[`result_basics.py`](result_basics.py)** - Error handling without exceptions *Learn: Result[E, T], Success/Failure,
   is_success()*

1. **[`result_patterns.py`](result_patterns.py)** - Railway-oriented programming *Learn: map(), flat_map(), error
   propagation*

### Phase 3: Functional Effects (3 examples)

1. **[`effect_basics.py`](effect_basics.py)** - Deferred computation with context *Learn: Effect[R, E, T], lazy
   evaluation, context passing*

1. **[`effect_patterns.py`](effect_patterns.py)** - Composing effects for complex workflows *Learn: Effect chains, error
   handling, practical patterns*

1. **[`computation_basics.py`](computation_basics.py)** - Wrapping functions for DI *Learn: Computation[R, E, T], dependency
   metadata*

### Phase 4: Advanced Techniques (3 examples)

1. **[`factory.py`](factory.py)** - Factory pattern with protocols *Learn: Protocol types, factory lambdas,
   implementation swapping*

1. **[`markers_advanced.py`](markers_advanced.py)** - Beyond Inject[T] *Learn: Param[T], Value[str], ConfigKey[str]*
1. **[`lazy_dependencies.py`](lazy_dependencies.py)** - Breaking circular dependencies *Learn: Lazy[T], cycle resolution
   strategies*

---

## Time Investment

**~75-90 minutes** to complete all 13 examples.

**Per Phase**:

- Phase 1 (DI): ~25 min
- Phase 2 (Result): ~15 min
- Phase 3 (Effects): ~20 min
- Phase 4 (Advanced): ~20 min

---

## Running Examples

### Individual Example

```bash
python -m examples.foundations.injector_basics
python -m examples.foundations.result_basics
```

### All Foundations (Recommended Order)

```bash
cd examples/foundations
for f in injector_basics injector_dependencies injector_providers injector_scopes \
         injector_async result_basics result_patterns effect_basics effect_patterns \
         computation_basics factory markers_advanced lazy_dependencies; do
    python -m examples.foundations.$f
done
```

### By Phase

```bash
# Phase 1: DI
for f in injector_basics injector_dependencies injector_scopes injector_async; do
    python -m examples.foundations.$f
done

# Phase 2: Result
for f in result_basics result_patterns; do
    python -m examples.foundations.$f
done

# Phase 3: Effects
for f in effect_basics effect_patterns computation_basics; do
    python -m examples.foundations.$f
done

# Phase 4: Advanced
for f in markers_advanced lazy_dependencies; do
    python -m examples.foundations.$f
done
```

---

## Concepts Covered

### Core Contracts

- ✅ Injector (registration, resolution, scopes, async)
- ✅ Result[E, T] (basics, composition, patterns)
- ✅ Effect[R, E, T] (basics, composition, patterns)
- ✅ Computation[R, E, T] (wrapping, metadata)

### Dependency Markers

- ✅ Inject[T] - Type-based injection
- ✅ Param[T] - Runtime parameters
- ✅ Value[str] - Named values
- ✅ ConfigKey[str] - Configuration
- ✅ Lazy[T] - Circular dependency breaking

---

## Next Steps

After completing foundations:

- Study [../dsl_and_pipelines/README.md](../dsl_and_pipelines/README.md) for Pipeline DSL
- Check [../data_ingestion/README.md](../data_ingestion/README.md) for data connectors
- Explore [../quant_scenarios/README.md](../quant_scenarios/README.md) for real-world quantitative
  finance examples

---

## Cross-References: Related Examples

Each example connects to other concepts. Here's how they relate:

### From injector_basics.py

- **Next**: [`injector_dependencies.py`](injector_dependencies.py) - Learn dependency graph construction
- **Advanced**: [`injector_scopes.py`](injector_scopes.py) - Understand lifecycle management
- **See also**: [`../notebooks/quickstart/hello_di.ipynb`](../notebooks/quickstart/hello_di.ipynb) - Interactive learning

### From result_basics.py

- **Next**: [`result_patterns.py`](result_patterns.py) - Composition patterns
- **Combine with**: [`effect_basics.py`](effect_basics.py) - Result + Reader monad
- **See also**: [`../notebooks/quickstart/result_patterns.ipynb`](../notebooks/quickstart/result_patterns.ipynb) - Interactive learning

### From effect_basics.py

- **Prerequisites**: [`result_patterns.py`](result_patterns.py) - Understand Result first
- **Next**: [`effect_patterns.py`](effect_patterns.py) - Advanced composition
- **Apply**: [`computation_basics.py`](computation_basics.py) - Wrap for DI

### From injector_async.py

- **Prerequisites**: [`injector_scopes.py`](injector_scopes.py) - Understand scopes
- **Compare**: [`effect_patterns.py`](effect_patterns.py) - Different concurrency model
- **Production**: [`../quant_scenarios/daily_factor_pipeline.py`](../quant_scenarios/daily_factor_pipeline.py) - Real async I/O

### From lazy_dependencies.py

- **Prerequisites**: [`injector_dependencies.py`](injector_dependencies.py) - Know dependency graphs
- **See also**: [`../notebooks/quickstart/hello_di.ipynb`](../notebooks/quickstart/hello_di.ipynb) - Error handling section
- **Pattern**: Breaks cycles without coupling

### From markers_advanced.py

- **Prerequisites**: [`injector_basics.py`](injector_basics.py) - Basic Inject[T] usage
- **See also**: [`../data_ingestion/rdbms_connector.py`](../data_ingestion/rdbms_connector.py) - ConfigKey in action
- **Advanced**: Param/Value/ConfigKey semantics

---

## Tips

1. **Follow the order** - Each example builds on previous concepts
1. **Run the code** - Don't only read, execute and experiment
1. **Read docstrings** - Each file explains what/why/how
1. **Modify and break** - Best way to learn is by experimenting
1. **Take breaks** - Absorb one phase before moving to next
1. **Use cross-references** - Jump to related examples when concepts connect
