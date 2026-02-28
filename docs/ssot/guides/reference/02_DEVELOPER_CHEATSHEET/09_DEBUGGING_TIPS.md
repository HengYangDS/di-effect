# Debugging Tips

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

### Inspect Dependency Graph

```python
from di_effect_core.injector.core import Injector

# Create an Injector
injector = Injector()

# Statistics (Return, Don't Print)
stats = injector.dependency_graph.get_statistics()
stats_snapshot = stats.to_dict()

# Export Mermaid/JSON
mermaid = injector.dependency_graph.to_mermaid(include_lazy=False)
graph_json = injector.dependency_graph.to_json(include_lazy=True)
```

### Detect Cycles

```python
from di_effect_core.injector.core import Injector

# Create an Injector
injector = Injector()

cycles = injector.dependency_graph.detect_cycles()
if cycles:
    cycle_count = len(cycles)
    cycle_summaries = [" -> ".join(t.__name__ for t in cycle) for cycle in cycles]
```

### Error Diagnostics

```python
from di_effect_core.injector.core import Injector
from di_effect_core.exceptions.missing import DependencyNotFoundError


class Databasee:
    pass


class Database:
    pass


# Create an Injector
injector = Injector()

try:
    injector.resolve(Database)  # typo
except DependencyNotFoundError as e:
    error_message = e.message
    suggestions = e.suggestions
    # Output: Did you mean: ['Databasee']
```

---
