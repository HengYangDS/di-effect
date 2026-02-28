# 7. Performance Terminology

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

### 7.1 Optimization

| Standard term (EN) | Gloss (EN)        | Forbidden terms      | Notes                        |
| ------------------ | ----------------- | -------------------- | ---------------------------- |
| compilation        | compilation       | build                | Dependency graph compilation |
| cache              | cache             | -                    | Noun                         |
| performance check  | performance check | benchmark, perf_test | Noun                         |
| throughput         | throughput        | -                    | Performance metric           |
| latency            | latency           | -                    | Performance metric           |

**Example**:

```python
# Correct
from typing import Any

compilation_time = 10  # ms
cache_hit_rate = 0.95


def run_performance_check() -> Any:
    return {"compilation_time": compilation_time, "cache_hit_rate": cache_hit_rate}


performance_result = run_performance_check()

# Incorrect
build_time = 10  # compilation is not build
```

---
