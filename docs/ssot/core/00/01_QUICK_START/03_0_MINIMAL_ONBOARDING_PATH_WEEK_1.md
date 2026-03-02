# 00 Minimal Onboarding Path (Week 1)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Quick Start Guide](../01_QUICK_START.md)

> **Section Goal**: Provide a lowest-friction path that covers roughly 20% of materials and reaches
> 80% day-to-day contribution readiness.

## Must Read (in order)

1. [DI+Effect Framework - SSOT Design Documentation](../../../README.md) - project map and package
   entry points
1. [DI + Effect Framework - Project Status Report](../00_STATUS.md) - current implementation status
   and quality baseline
1. [Architecture Layers and DSL](../../01/01_LAYERS_DSL.md) - five-layer mental model
1. [ADR-002](../../../adr/current/ADR-002-EFFECT_FIVE_LAYER.md) - architecture decision anchor
1. [Testing Strategy](../../../guides/reference/04_TESTING_STRATEGY.md)
   \- test and verification expectations

### Day-1 Command Checklist

```bash
# Environment and dependency baseline
python -m pip install -U pip
python -m pip install -e ".[dev,test]"

# Fast safety checks (changed-only)
python -m scripts.run.run_policy --mode fast --changed-only

# Core smoke tests
python -m pytest tests/unit/di_effect_core -q
```

### Exit Criteria (End of Week 1)

- Can explain `Result -> Effect -> Computation -> Dependency -> Injector` in own words.
- Can add one dependency-injected service and pass existing unit tests.
- Can run policy gates locally and interpret first failing check.
