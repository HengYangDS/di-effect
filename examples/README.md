# di-effect Examples

**Learn di-effect through progressive, hands-on examples.**

## Quick Start

```bash
# Install core package
pip install -e packages/di-effect-core

# Run your first example
python -m examples.basics.hello_di
```

## Learning Path

### 📚 Basics (Start Here)

**Core concepts in progressive order. Each example introduces 1-2 new concepts.**

1. **`hello_di.py`** - Your first DI example
   *Concepts: Service registration, Inject[T], resolution*

2. **`injector_graph.py`** - DI dependency graph construction
   *Concepts: Dependency chains, auto-wiring, graph resolution*

3. **`result.py`** - Error handling without exceptions
   *Concepts: Result[E, T], Success/Failure, is_success()*

4. **`result_composition.py`** - Railway-oriented programming
   *Concepts: map(), flat_map(), error propagation*

5. **`scopes.py`** - Service lifecycle management
   *Concepts: SINGLETON vs TRANSIENT scopes*

6. **`effect.py`** - Deferred computation with context
   *Concepts: Effect[R, E, T], lazy evaluation, context passing*

7. **`effect_composition.py`** - Composing effects for complex workflows
   *Concepts: Effect chains, error handling, practical patterns*

8. **`computation.py`** - Wrapping functions for DI
   *Concepts: Computation[R, E, T], dependency metadata*

9. **`async_di.py`** - Concurrent dependency resolution
   *Concepts: AsyncInjector, parallel execution*

**Time investment**: ~45-60 minutes
**Prerequisites**: Basic Python knowledge

### 🎨 Patterns

**Design patterns implemented with DI.**

- **`factory.py`** - Factory pattern with Protocol interfaces
- **`pipeline.py`** - Data pipeline composition with Spec/Plan/Runner

**When to study**: After completing Basics
**Use case**: Building reusable, composable components

### 🔌 Integrations

**Integrate di-effect with popular frameworks.**

- **`web_flask.py`** - Flask/WSGI application integration
- **`database.py`** - Database connection factories with DI
- **`dataframe_io.py`** - DataFrame I/O with DI patterns

**When to study**: When building real applications
**Prerequisites**: Basics + Patterns

### 🚀 Real World

**Complete application examples combining multiple concepts.**

- **`order_processing.py`** - Order processing system (DI + Result + Scopes)
- **`data_pipeline.py`** - ETL data pipeline (Effect + Computation)

**When to study**: After Integrations
**Purpose**: See how everything fits together

---

## Architecture Alignment

Examples follow di-effect's four-layer architecture:

```
📖 Basics       → Contracts layer (Result, Effect, Computation, Injector)
🎨 Patterns     → Tools layer (composition utilities)
🔌 Integrations → Tools layer (external system adapters)
🚀 Real World   → Solutions layer (complete applications)
```

**Reference**: [Architecture Overview](../docs/ARCHITECTURE.md)

---

## Design Principles

Each example demonstrates:

- **Single Concept Focus** - One example = one core idea
- **Progressive Complexity** - From simple to advanced
- **Runnable Code** - Every example has `main()` and runs standalone
- **Best Practices** - Shows the recommended way, not just possible ways

---

## Running Examples

### Individual Example

```bash
python -m examples.basics.hello_di
python -m examples.patterns.factory
python -m examples.real_world.order_processing
```

### All Examples in a Category

```bash
# Run all basics examples
for f in examples/basics/*.py; do python -m examples.basics.$(basename $f .py); done
```

---

## Contributing Examples

When adding new examples:

1. **Choose the right category**:
   - New concept? → `basics/`
   - Design pattern? → `patterns/`
   - Framework integration? → `integrations/`
   - Complete app? → `real_world/`

2. **Follow naming conventions**:
   - Semantic names (not numbers): `hello_di.py`, not `01_di.py`
   - One concept per file: `factory.py`, not `factory_and_strategy.py`

3. **Structure**: `imports → helpers → main() → if __name__`

4. **Keep it simple**: 100-300 lines ideal, max 500 lines

---

## Next Steps

1. ✅ Complete [Basics](basics/) (7 examples, ~30 min)
2. 📖 Read [Architecture Guide](../docs/ARCHITECTURE.md)
3. 🎨 Study [Patterns](patterns/) for reusable designs
4. 🔌 Check [Integrations](integrations/) for your framework
5. 🚀 Build something with [Real World](real_world/) as reference

---

## Additional Resources

- **Documentation**: [docs/](../docs/)
- **API Reference**: [packages/di-effect-core/](../packages/di-effect-core/)
- **Guidelines**: [rules/guidelines.md](../rules/guidelines.md)
- **Integration Tests**: [tests/integration/](../tests/integration/) (for POC-level examples)
