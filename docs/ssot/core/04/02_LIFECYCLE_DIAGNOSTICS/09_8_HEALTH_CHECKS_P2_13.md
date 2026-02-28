# 8. Health checks - P2-13

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_LIFECYCLE_DIAGNOSTICS.md](../02_LIFECYCLE_DIAGNOSTICS.md)

> **Section Goal**: Provide production health monitoring for DI injectors, supporting K8s probes and
> Prometheus metrics (optional observability extra).

**Implementation phase**: Phase 4 (production readiness)

### 8.1 Health state transitions

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph S1["Healthy"]
 direction TB
 H1["HEALTHY"]
 H2["All deps available"]
 end
 subgraph S2["Degraded"]
 direction TB
 D1["DEGRADED"]
 D2["Optional dep fail"]
 end
 subgraph S3["Unhealthy"]
 direction TB
 U1["UNHEALTHY"]
 U2["Critical dep fail"]
 end
 S1 -->|optional failure| S2
 S2 -->|critical failure| S3
 S2 -->|recovery| S1
 S3 -->|recovery| S1
 classDef layer1 fill:#e8f5e9,stroke:#4caf50,stroke-width:2px,color:#212121
 classDef layer2 fill:#fff8e1,stroke:#ffa000,stroke-width:2px,color:#212121
 classDef layer3 fill:#ffebee,stroke:#f44336,stroke-width:2px,color:#212121
 class H1,H2 layer1
 class D1,D2 layer2
 class U1,U2 layer3
```

#### Diagram highlights (continued 5)

1. **Three-state model**: HEALTHY -> DEGRADED -> UNHEALTHY.
2. **Progressive degradation**: optional failure -> degraded, critical failure -> unhealthy.
3. **Recoverability**: both degraded and unhealthy can return to healthy.
4. **Color semantics**: green healthy, yellow warning, red failure.

**Key takeaway**: staged health states support graceful degradation.

### 8.2 Core implementation

```python
"""Health checks (P2-13)."""

from typing import Any, Dict


class HealthCheck:
    """DI injector health check."""

    def check(self) -> Dict[str, Any]:
        """Run health check."""
        checks = {}
        critical_failed = False
        optional_failed = False

        for dep_type in self.injector._registry.all_types():
            result = self._check_dependency(dep_type)
            checks[dep_type.__name__] = result

            if result["status"] != "pass":
                if dep_type in self._critical_dependencies:
                    critical_failed = True
                elif dep_type in self._optional_dependencies:
                    optional_failed = True

        status = self._determine_status(critical_failed, optional_failed)
        return {"status": status, "checks": checks}
```

### 8.3 K8s integration

| Probe     | Path            | Purpose               | Failure action            |
| --------- | --------------- | --------------------- | ------------------------- |
| Liveness  | `/health/live`  | process liveness      | restart pod               |
| Readiness | `/health/ready` | readiness for traffic | remove from load balancer |

---
