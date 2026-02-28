# 0. Minimal Onboarding Path (Week 1)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_QUICK_START.md](../01_QUICK_START.md)

> **Section Goal**: Provide a lowest-friction path that covers roughly 20% of materials and reaches
> 80% day-to-day contribution readiness.

### 0.1 Must Read (in order)

1. [README.md](../../../README.md) - project map and package entry points
2. [../00/00_STATUS.md](../00/00_STATUS.md) - current implementation status and quality baseline
3. [../01/01_LAYERS_DSL.md](../01/01_LAYERS_DSL.md) - five-layer mental model
4. [../../adr/ADR-002-EFFECT_FIVE_LAYER.md](../../adr/ADR-002-EFFECT_FIVE_LAYER.md) - architecture
   decision anchor
5. [../../guides/reference/04_TESTING_STRATEGY.md](../../guides/reference/04_TESTING_STRATEGY.md) -
   test and verification expectations

### 0.2 Day-1 Command Checklist

```bash
# Environment and dependency baseline
python -m pip install -U pip
python -m pip install -e ".[dev,test]"

# Fast safety checks (changed-only)
python -m scripts.run.run_policy --mode fast --changed-only

# Core smoke tests
python -m pytest tests/unit/di_effect_core -q
```

### 0.3 Exit Criteria (End of Week 1)

- Can explain `Result -> Effect -> Computation -> Dependency -> Injector` in own words.
- Can add one dependency-injected service and pass existing unit tests.
- Can run policy gates locally and interpret first failing check.

---
