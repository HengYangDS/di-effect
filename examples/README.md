# di-effect Examples

**Learn di-effect through progressive, hands-on examples.**

## Quick Start

```bash
# Install core package
pip install -e packages/di-effect-core

# Run your first example
python -m examples.basics.injector_basics
```

## Learning Path

### 📚 Basics (Start Here)

**Core concepts in optimal learning order - each builds on previous concepts.**

#### Phase 1: Dependency Injection
1. **`injector_basics.py`** - Your first DI example
   *Learn: Service registration, Inject[T], resolution*

2. **`injector_dependencies.py`** - Dependency graph construction
   *Learn: Dependency chains, auto-wiring*

3. **`injector_scopes.py`** - Service lifecycle
   *Learn: SINGLETON vs TRANSIENT*

4. **`injector_async.py`** - Concurrent resolution
   *Learn: AsyncInjector, parallel execution*

#### Phase 2: Error Handling
5. **`result_basics.py`** - Explicit error handling
   *Learn: Result[E, T], Success/Failure*

6. **`result_patterns.py`** - Railway-oriented programming
   *Learn: map(), flat_map(), error propagation*

#### Phase 3: Functional Effects
7. **`effect_basics.py`** - Deferred computation
   *Learn: Effect[R, E, T], lazy evaluation*

8. **`effect_patterns.py`** - Effect composition
   *Learn: Effect chains, practical patterns*

9. **`computation_basics.py`** - Function wrapping
   *Learn: Computation[R, E, T], metadata*

#### Phase 4: Advanced Techniques
10. **`markers_advanced.py`** - Beyond Inject[T]
    *Learn: Param[T], Value[str], ConfigKey[str]*

11. **`lazy_dependencies.py`** - Breaking circular dependencies
    *Learn: Lazy[T], cycle resolution*

**Time investment**: ~60-75 minutes
**Prerequisites**: Basic Python knowledge

---

### 🎨 Patterns

**Design patterns implemented with di-effect.**

- **`factory.py`** - Factory pattern with Protocol
- **`pipeline.py`** - Spec/Plan/Runner separation

**When to study**: After Basics Phase 3
**Use case**: Building reusable components

---

### 🔌 Integrations

**Framework and library integrations.**

- **`web_flask.py`** - Flask/WSGI integration
- **`database.py`** - Database connection factories
- **`dataframe_io.py`** - DataFrame I/O patterns

**When to study**: When building real applications
**Prerequisites**: Basics complete

---

### 🚀 Real World

**Complete applications combining multiple concepts.**

- **`order_processing.py`** - E-commerce order workflow
  *Combines: DI + Result + Scopes + Validation*

- **`data_pipeline.py`** - ETL data transformation
  *Combines: Effect + Computation + Pipelines*

**When to study**: After Integrations
**Purpose**: See production-ready patterns

---

## Architecture Alignment

Examples follow di-effect's **Dao-Fa-Shu-Yong** architecture:

```
📖 Basics       → Fa (Contracts): Result, Effect, Computation, Injector
🎨 Patterns     → Shu (Tools): Composition utilities
🔌 Integrations → Shu (Tools): External adapters
🚀 Real World   → Yong (Solutions): Complete applications
```

**Reference**: [Architecture Overview](../docs/ARCHITECTURE.md)

---

## Running Examples

### Individual Example

```bash
python -m examples.basics.injector_basics
python -m examples.patterns.factory
python -m examples.real_world.order_processing
```

### All Examples in Category

```bash
# All basics (recommended order)
for f in injector_basics injector_dependencies injector_scopes injector_async \
         result_basics result_patterns effect_basics effect_patterns \
         computation_basics markers_advanced lazy_dependencies; do
    python -m examples.basics.$f
done
```

---

## Design Principles

Each example demonstrates:

- **Single Concept Focus** - One core idea per example
- **Progressive Complexity** - Each builds on previous
- **Runnable Code** - Every example has main() and runs standalone
- **Best Practices** - Shows recommended patterns, not just possibilities
- **Realistic Scenarios** - Practical, not contrived

---

## Contributing Examples

### Choosing the Right Category

- **New core concept?** → `basics/`
- **Design pattern?** → `patterns/`
- **Framework integration?** → `integrations/`
- **Complete application?** → `real_world/`

### Naming Conventions

- **Basics**: `{concept}_{level}.py` (e.g., `result_basics.py`, `result_patterns.py`)
- **Others**: `{descriptive_name}.py` (e.g., `factory.py`, `web_flask.py`)
- No numeric prefixes
- Use full words, not abbreviations

### Structure

```python
"""Title - Description.

Demonstrates: key concepts
Run: python -m examples.category.filename
"""

# Imports
# Examples
# Main with clear output

if __name__ == '__main__':
    main()
```

### Guidelines

- 100-300 lines ideal, max 500 lines
- Follow [rules/guidelines.md](../rules/guidelines.md)
- Include docstring explaining what/why/how
- Clear output showing the concept

---

## Coverage Map

### Core Contracts (100% covered)
- ✅ Injector (basics, dependencies, scopes, async)
- ✅ Result (basics, patterns)
- ✅ Effect (basics, patterns)
- ✅ Computation (basics)

### Markers (100% covered)
- ✅ Inject[T]
- ✅ Param[T]
- ✅ Value[str]
- ✅ ConfigKey[str]
- ✅ Lazy[T]

### Patterns
- ✅ Factory
- ✅ Pipeline (Spec/Plan/Runner)
- 🔲 Strategy (future)
- 🔲 Observer (future)

---

## Next Steps

1. ✅ Complete [Basics](basics/) (11 examples, ~60-75 min)
2. 📖 Read [Architecture Guide](../docs/ARCHITECTURE.md)
3. 🎨 Study [Patterns](patterns/) for reusable designs
4. 🔌 Check [Integrations](integrations/) for your framework
5. 🚀 Build with [Real World](real_world/) as reference
6. 📚 Deep dive: [ADRs](../docs/ssot/adr/), [SSOT](../docs/ssot/)

---

## Additional Resources

- **API Reference**: [packages/di-effect-core/](../packages/di-effect-core/)
- **Guidelines**: [rules/guidelines.md](../rules/guidelines.md)
- **Integration Tests**: [tests/integration/](../tests/integration/)
- **SSOT Documentation**: [docs/ssot/](../docs/ssot/)
