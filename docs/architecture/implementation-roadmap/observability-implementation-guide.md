---
Status: stable
Date: 2026-04-14
---

# Observability Implementation Guide - ADR-011

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)
- **Back**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)

## Observability Implementation Guide - ADR-011

### Core Principles

**Data-only output**: Framework core returns structured data objects; callers handle formatting and
output.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Core["Framework core"] --> Data["Data objects"] --> Caller["Caller code"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Core,Data,Caller step
```

**Key principle**: Core never prints; core returns data.

#### Implementation Patterns

#### Pattern 1: Development/Debug - Simple Formatting

```python
from di_effect_core.injector.variants.core import Injector


def format_statistics_text(stats) -> str:
    return (
        "Dependency Graph Statistics:\n"
        f"Nodes: {stats.node_count}\n"
        f"Edges: {stats.edge_count}\n"
        f"DAG: {stats.is_dag}"
    )


injector = Injector()
graph = injector.dependency_graph
stats = graph.get_statistics()
formatted = format_statistics_text(stats)
```

#### Pattern 2: Production - Structured Logging

```python
import structlog
from di_effect_core.injector.variants.core import Injector

logger = structlog.get_logger()
injector = Injector()
graph = injector.dependency_graph
stats = graph.get_statistics()
logger.info("graph_statistics", **stats.to_dict())
```

#### Pattern 3: Monitoring/APM Integration - extension-only

```python
## extension-only: di-effect-observability
from opentelemetry import metrics
from di_effect_core.injector.variants.core import Injector

meter = metrics.get_meter("di_effect")
node_gauge = meter.create_gauge("di.graph.nodes")

injector = Injector()
graph = injector.dependency_graph
stats = graph.get_statistics()
node_gauge.set(stats.node_count)
```

#### Data Class Definitions

```python
from di_effect_compat.runtime.attrs import frozen
from typing import Dict, Mapping, Optional, Tuple


@frozen
class GraphStatistics:
    """Dependency graph statistics."""

    node_count: int
    edge_count: int
    scope_distribution: Dict[str, int]
    is_dag: bool
    avg_dependencies: float
    max_dependencies: Optional[Tuple[str, str, int]]

    @property
    def has_cycles(self) -> bool:
        return not self.is_dag

    def to_dict(self) -> Mapping[str, object]:
        max_dep = self.max_dependencies
        return {
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "scope_distribution": self.scope_distribution,
            "is_dag": self.is_dag,
            "avg_dependencies": self.avg_dependencies,
            "max_dependencies": (
                {
                    "id": max_dep[0],
                    "name": max_dep[1],
                    "count": max_dep[2],
                }
                if max_dep
                else None
            ),
        }


@frozen
class ResolutionMetrics:
    """Dependency resolution metrics."""

    resolution_time_ms: float
    cache_hits: int
    cache_misses: int
    dependencies_resolved: int
    compilation_time_ms: float
    max_stack_depth: int = 0
    graph_size: int = 0
    cache_pressure: float = 0.0
    singleton_count: int = 0
    max_singletons: Optional[int] = None

    def to_dict(self) -> Mapping[str, object]:
        total = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / total) if total else 0.0
        return {
            "resolution_time_ms": self.resolution_time_ms,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "dependencies_resolved": self.dependencies_resolved,
            "compilation_time_ms": self.compilation_time_ms,
            "cache_hit_rate": hit_rate,
            "max_stack_depth": self.max_stack_depth,
            "graph_size": self.graph_size,
            "cache_pressure": self.cache_pressure,
            "singleton_count": self.singleton_count,
            "max_singletons": self.max_singletons,
        }
```

#### Testing Strategy

```python
from typing import Any
import io
import sys

from di_effect_core.graph.stats import GraphStatistics
from di_effect_core.injector.variants.core import Injector


class Database:
    pass


def test_no_stdout_pollution() -> Any:
    """Ensure core operations produce no stdout output."""
    captured = io.StringIO()
    sys.stdout = captured

    try:
        injector = Injector()
        injector.register(Database, lambda: Database())
        injector.resolve(Database)
        graph = injector.dependency_graph
        stats = graph.get_statistics()
    finally:
        sys.stdout = sys.__stdout__

    assert captured.getvalue() == "", "Core should not print to stdout"
    assert stats.node_count >= 0
```
