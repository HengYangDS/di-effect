# Foundations Examples

---

## Core di-effect concepts in optimal learning order.

---

## Learning Path

Work through these examples in 4 phases:

### Phase 1: Dependency Injection (5 examples)

1. **[`dependency_injection/injector_basics.py`][ref-5]** - Your first DI example *Learn: Service
   registration, Inject[T], resolution*
1. **[`dependency_injection/injector_dependencies.py`][ref-6]** - Dependency graph construction
   *Learn: Dependency chains, auto-wiring, graph resolution*
1. **[`dependency_injection/injector_providers.py`][ref-7]** - Provider pattern with factory
   functions *Learn: register(factory=...), provider functions, lazy initialization*
1. **[`dependency_injection/injector_scopes.py`][ref-8]** - Service lifecycle management *Learn:
   SINGLETON vs TRANSIENT scopes*
1. **[`dependency_injection/injector_async.py`][ref-9]** - Concurrent dependency resolution *Learn:
   AsyncInjector, parallel execution*

### Phase 2: Error Handling (2 examples)

1. **[`results/result_basics.py`](results/result_basics.py)** - Error handling without exceptions
   *Learn: Result[E, T], Success/Failure, is_success()*
1. **[`results/result_patterns.py`](results/result_patterns.py)** - Railway-oriented programming
   *Learn: map(), flat_map(), error propagation*

### Phase 3: Functional Effects (3 examples)

1. **[`effects/effect_basics.py`](effects/effect_basics.py)** - Deferred computation with context
   *Learn: Effect[R, E, T], lazy evaluation, context passing*
1. **[`effects/effect_patterns.py`](effects/effect_patterns.py)** - Composing effects for complex
   workflows *Learn: Effect chains, error handling, practical patterns*
1. **[`effects/computation_basics.py`](effects/computation_basics.py)** - Wrapping functions for DI
   *Learn: Computation[R, E, T], dependency metadata*

### Phase 4: Advanced Techniques (3 examples)

1. **[`advanced/factory.py`](advanced/factory.py)** - Factory pattern with protocols *Learn:
   Protocol types, factory lambdas, implementation swapping*
1. **[`advanced/markers.py`](advanced/markers.py)** - Beyond Inject[T] *Learn: Param[T], Value[str],
   ConfigKey[str]*
1. **[`advanced/lazy_dependencies.py`](advanced/lazy_dependencies.py)** - Breaking circular
   dependencies *Learn: Lazy[T], cycle resolution strategies*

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
di-effect repo workflow examples --example examples.foundations.dependency_injection.injector_basics
di-effect repo workflow examples --example examples.foundations.results.result_basics
```

### All Foundations (Recommended Order)

```bash
for module in \
    examples.foundations.dependency_injection.injector_basics \
    examples.foundations.dependency_injection.injector_dependencies \
    examples.foundations.dependency_injection.injector_providers \
    examples.foundations.dependency_injection.injector_scopes \
    examples.foundations.dependency_injection.injector_async \
    examples.foundations.results.result_basics \
    examples.foundations.results.result_patterns \
    examples.foundations.effects.effect_basics \
    examples.foundations.effects.effect_patterns \
    examples.foundations.effects.computation_basics \
    examples.foundations.advanced.factory \
    examples.foundations.advanced.markers \
    examples.foundations.advanced.lazy_dependencies; do
    di-effect repo workflow examples --example "$module"
done
```

### By Phase

```bash
# Phase 1: DI
di-effect repo workflow examples --example examples.foundations.dependency_injection.injector_basics
di-effect repo workflow examples --example examples.foundations.dependency_injection.injector_dependencies
di-effect repo workflow examples --example examples.foundations.dependency_injection.injector_scopes
di-effect repo workflow examples --example examples.foundations.dependency_injection.injector_async

# Phase 2: Result
di-effect repo workflow examples --example examples.foundations.results.result_basics
di-effect repo workflow examples --example examples.foundations.results.result_patterns

# Phase 3: Effects
di-effect repo workflow examples --example examples.foundations.effects.effect_basics
di-effect repo workflow examples --example examples.foundations.effects.effect_patterns
di-effect repo workflow examples --example examples.foundations.effects.computation_basics

# Phase 4: Advanced
di-effect repo workflow examples --example examples.foundations.advanced.factory
di-effect repo workflow examples --example examples.foundations.advanced.markers
di-effect repo workflow examples --example examples.foundations.advanced.lazy_dependencies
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

### From dependency_injection/injector_basics.py

- **Next**: [`dependency_injection/injector_dependencies.py`][ref-1] - Learn dependency graph
  construction
- **Advanced**: [`dependency_injection/injector_scopes.py`](dependency_injection/injector_scopes.py)
  \- Understand lifecycle management
- **See also**: [`../notebooks/quickstart/hello_di.ipynb`](../notebooks/quickstart/hello_di.ipynb) -
  Interactive learning

### From results/result_basics.py

- **Next**: [`results/result_patterns.py`](results/result_patterns.py) - Composition patterns
- **Combine with**: [`effects/effect_basics.py`](effects/effect_basics.py) - Result + Reader monad
- **See also**: [`../notebooks/quickstart/result_patterns.ipynb`][ref-2] - Interactive learning

### From effects/effect_basics.py

- **Prerequisites**: [`results/result_patterns.py`](results/result_patterns.py) - Understand Result
  first
- **Next**: [`effects/effect_patterns.py`](effects/effect_patterns.py) - Advanced composition
- **Apply**: [`effects/computation_basics.py`](effects/computation_basics.py) - Wrap for DI

### From dependency_injection/injector_async.py

- **Prerequisites**:
  [`dependency_injection/injector_scopes.py`](dependency_injection/injector_scopes.py) - Understand
  scopes
- **Compare**: [`effects/effect_patterns.py`](effects/effect_patterns.py) - Different concurrency
  model
- **Production**: [`../quant_scenarios/daily_factor_pipeline.py`][ref-3] - Real async I/O

### From advanced/lazy_dependencies.py

- **Prerequisites**: [`dependency_injection/injector_dependencies.py`][ref-4] - Know dependency
  graphs
- **See also**: [`../notebooks/quickstart/hello_di.ipynb`](../notebooks/quickstart/hello_di.ipynb) -
  Error handling section
- **Pattern**: Breaks cycles without coupling

### From advanced/markers.py

- **Prerequisites**:
  [`dependency_injection/injector_basics.py`](dependency_injection/injector_basics.py) - Basic
  Inject[T] usage
- **See also**: [`../data_ingestion/connectors/rdbms.py`](../data_ingestion/connectors/rdbms.py) -
  ConfigKey in action
- **Advanced**: Param/Value/ConfigKey semantics

---

## Tips

1. **Follow the order** - Each example builds on previous concepts
1. **Run the code** - Don't only read, execute and experiment
1. **Read docstrings** - Each file explains what/why/how
1. **Modify and break** - Best way to learn is by experimenting
1. **Take breaks** - Absorb one phase before moving to next
1. **Use cross-references** - Jump to related examples when concepts connect

[ref-1]: dependency_injection/injector_dependencies.py
[ref-2]: ../notebooks/quickstart/result_patterns.ipynb
[ref-3]: ../quant_scenarios/daily_factor_pipeline.py
[ref-4]: dependency_injection/injector_dependencies.py
[ref-5]: dependency_injection/injector_basics.py
[ref-6]: dependency_injection/injector_dependencies.py
[ref-7]: dependency_injection/injector_providers.py
[ref-8]: dependency_injection/injector_scopes.py
[ref-9]: dependency_injection/injector_async.py
