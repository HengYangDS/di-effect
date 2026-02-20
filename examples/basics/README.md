# Basics Examples

**Core di-effect concepts in progressive order.**

## Learning Path

Work through these examples in order. Each introduces 1-2 new concepts:

1. **`hello_di.py`** - Your first DI example
   *Learn: Service registration, Inject[T], resolution*

2. **`injector_graph.py`** - DI dependency graph construction
   *Learn: Dependency chains, auto-wiring, graph resolution*

3. **`result.py`** - Error handling without exceptions
   *Learn: Result[E, T], Success/Failure, is_success()*

4. **`result_composition.py`** - Railway-oriented programming
   *Learn: map(), flat_map(), error propagation*

5. **`scopes.py`** - Service lifecycle management
   *Learn: SINGLETON vs TRANSIENT scopes*

6. **`effect.py`** - Deferred computation with context
   *Learn: Effect[R, E, T], lazy evaluation, context passing*

7. **`effect_composition.py`** - Composing effects for complex workflows
   *Learn: Effect chains, error handling, practical patterns*

8. **`computation.py`** - Wrapping functions for DI
   *Learn: Computation[R, E, T], dependency metadata*

9. **`async_di.py`** - Concurrent dependency resolution
   *Learn: AsyncInjector, parallel execution*

## Time Investment

**~45-60 minutes** to complete all 9 examples.

## Running Examples

```bash
# Individual
python -m examples.basics.hello_di

# All basics examples
cd examples/basics
for f in *.py; do python -m examples.basics.$(basename $f .py); done
```

## Next Steps

After completing basics:
- Study [../patterns/](../patterns/) for design patterns
- Check [../integrations/](../integrations/) for framework integration
- Build with [../real_world/](../real_world/) as reference
