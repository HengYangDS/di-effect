# Alternatives

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-001-IMMUTABILITY.md](../ADR-001-IMMUTABILITY.md)

| Option          | Assessment                                                                      | Conclusion                               |
| --------------- | ------------------------------------------------------------------------------- | ---------------------------------------- |
| dataclasses     | Python 3.6 requires backport; shallow immutability; weaker ecosystem than attrs | Not adopted                              |
| Pure pyrsistent | Clear abstraction but slower on hot paths                                       | Use only off the hot path                |
| Pure immutables | Fast but low-level API                                                          | Not suitable for complex object modeling |
| Custom stores   | Controllable but high maintenance cost                                          | Not recommended                          |

---
