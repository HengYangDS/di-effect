# Migration Strategy

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Progressive Migration - recommended

```python
# Phase 1: coexist
from dependency_injector import containers
from di_effect_core.injector.core import Injector

# Old container
old_container = containers.DynamicContainer()

# New injector
new_di = Injector()

# Phase 2: migrate modules incrementally
# - Week 1: migrate UserService module
# - Week 2: migrate OrderService module
# - Week 3: migrate PaymentService module

# Phase 3: remove old framework
# - Verify all functionality migrated
# - Remove dependency-injector dependency
# - Clean up old code
```

### Big-Bang Migration - not recommended

Only for:

- Very small projects (\<500 LOC)
- Meets SSOT coverage targets (line >=95%, branch >=90%, critical paths 100%)
- Can tolerate short interruptions
