# Alternatives

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-029-MAPBACKEND_STRATEGY.md](../ADR-029-MAPBACKEND_STRATEGY.md)

| Option             | Assessment                    | Conclusion  |
| ------------------ | ----------------------------- | ----------- |
| Always pyrsistent  | Slower hot-path performance   | Not adopted |
| Always immutables  | C-extension availability risk | Not adopted |
| Custom map backend | Higher maintenance cost       | Not adopted |

---
