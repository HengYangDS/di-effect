# Basics Examples

**Core di-effect concepts in progressive order.**

## Learning Path

Work through these examples in order. Each introduces 1-2 new concepts:

1. **`hello_di.py`** - Your first DI example
   *Learn: Service registration, Inject[T], resolution*

2. **`result.py`** - Error handling without exceptions
   *Learn: Result[E, T], Success/Failure, is_success()*

3. **`result_composition.py`** - Railway-oriented programming
   *Learn: map(), flat_map(), error propagation*

4. **`scopes.py`** - Service lifecycle management
   *Learn: SINGLETON vs TRANSIENT scopes*

5. **`effect.py`** - Deferred computation with context
   *Learn: Effect[R, E, T], lazy evaluation, context passing*

6. **`computation.py`** - Wrapping functions for DI
   *Learn: Computation[R, E, T], dependency metadata*

7. **`async_di.py`** - Concurrent dependency resolution
   *Learn: AsyncInjector, parallel execution*

## Time Investment

**~30-45 minutes** to complete all 7 examples.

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
