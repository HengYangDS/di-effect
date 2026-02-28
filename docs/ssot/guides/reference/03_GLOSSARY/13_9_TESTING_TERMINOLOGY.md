# 9. Testing Terminology

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

### 9.1 Testing Tools

| Standard term (EN) | Gloss (EN) | Forbidden terms | Notes              |
| ------------------ | ---------- | --------------- | ------------------ |
| mock               | mock       | fake, stub      | Test double        |
| override           | override   | replace         | Temporary override |
| reset              | reset      | clear           | Reset state        |
| snapshot           | snapshot   | backup          | Saved state        |

**Example**:

```python
# Correct
from di_effect_core.injector.core import Injector


class EmailService:
    def __init__(self) -> None:
        self.sent = []

    def send(self, to: str, msg: str) -> None:
        self.sent.append((to, msg))


mock_email = EmailService()

injector = Injector()
injector.register(EmailService, lambda: mock_email, override=True)

# Test isolation via new Injector (reset/snapshot semantics)
test_injector = Injector()
```

### 9.2 Validation and Parity

| Standard term (EN)            | Gloss (EN)                    | Forbidden terms                              | Notes                                                                  |
| ----------------------------- | ----------------------------- | -------------------------------------------- | ---------------------------------------------------------------------- |
| Deterministic export ordering | deterministic export ordering | export determinism, deterministic exports    | Stable adapter export identifiers and ordering with fixed tie-breakers |
| Local parity                  | local parity                  | local equivalence, local/orchestrator parity | Local Injector behavior matches adapter export semantics               |
| Adapter parity                | adapter parity                | cross-orchestrator parity                    | Exports across orchestrators preserve equivalent semantics             |
| Strict validation             | strict validation             | hard validation                              | CI mode: invalid metadata -> error; runtime warns                      |
| Runtime context               | runtime context (adapter)     | run context                                  | Normalized `run_id/task_id/schedule_time/attempt/upstream_tasks`       |

---
