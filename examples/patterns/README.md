# Patterns Examples

**Design patterns implemented with di-effect.**

## Available Patterns

- **`factory.py`** - Factory pattern with Protocol interfaces
  *Use Protocol for abstract factories, DI for concrete implementations*

- **`pipeline.py`** - Data pipeline composition with Spec/Plan/Runner
  *Separate declaration (Spec) from execution (Runner)*

## When to Study

**After completing** [../basics/](../basics/)

These examples show how di-effect enables clean implementation of classic design patterns.

## Running

```bash
python -m examples.patterns.factory
python -m examples.patterns.pipeline
```

## Concepts Demonstrated

- **Protocol-based design** - Abstract interfaces without inheritance
- **Composition** - Building complex behavior from simple parts
- **Separation of concerns** - Declaration vs execution
- **Dependency injection** - Loose coupling between components

## Next Steps

- Apply patterns in [../integrations/](../integrations/)
- See complete applications in [../real_world/](../real_world/)
