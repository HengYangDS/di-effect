# Lifecycle and Diagnostics - Runtime Health Checks

- **Status**: Active
- **Last Updated**: 2026-03-31
- **Reference map**: [Lifecycle and Diagnostics](lifecycle-and-diagnostics-runtime.md)
- **Parent**: [Lifecycle and Diagnostics](lifecycle-and-diagnostics-runtime.md)
- **Purpose**: Runtime health-state guidance and appendix navigation extracted from the main lifecycle guide.

______________________________________________________________________

## Health checks - Runtime tiers

> **Section Goal**: Provide production health monitoring for DI injectors, supporting K8s probes and
> Prometheus metrics (optional observability extra).

**Implementation phase**: Phase 4 (production readiness)

### Health state transitions

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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
1. **Progressive degradation**: optional failure -> degraded, critical failure -> unhealthy.
1. **Recoverability**: both degraded and unhealthy can return to healthy.
1. **Color semantics**: green healthy, yellow warning, red failure.

**Key takeaway**: staged health states support graceful degradation.

#### Core implementation

```python
"""Health checks (runtime tiers)."""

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

#### K8s integration

| Probe     | Path            | Purpose               | Failure action            |
| --------- | --------------- | --------------------- | ------------------------- |
| Liveness  | `/health/live`  | process liveness      | restart pod               |
| Readiness | `/health/ready` | readiness for traffic | remove from load balancer |

______________________________________________________________________

## Lifecycle and Diagnostics

- **Document Series**: 04 Advanced Features (Part 2/2)
- **Previous**: [Lifecycle and Diagnostics](lifecycle-and-diagnostics-runtime.md)
- **Next**: [Implementation Guide](implementation-roadmap.md)
- **Reading Time**: 25 minutes

### Section Index

This document is split into focused sections:

- This Document Covers
- Target Audience
- Prerequisites
- Constructor injection
- Lazy[T] cycle handling (see section below)
- Lifecycle protocol
- Enhanced error diagnostics (see section below)
- Completeness checks
- Health checks - Runtime tiers
- Next Steps

For cross-links and navigation, use the section index above.
