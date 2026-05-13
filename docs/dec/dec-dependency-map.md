---
Status: stable
Date: 2026-05-12
---

# DEC Dependency Map

- **Status**: Active
- **Last Updated**: 2026-05-12
- **Reference map**: [DEC Index](README.md)

This map lists DEC-to-DEC references for impact analysis. It is a navigation aid, not a replacement
for the decision text inside each DEC.

---

## Reference Map

| DEC     | References (DEC IDs) |
| ------- | -------------------- |
| DEC-001 | DEC-008              |
| DEC-002 | DEC-003              |
| DEC-003 | DEC-002              |
| DEC-004 | -                    |
| DEC-005 | DEC-008              |
| DEC-006 | DEC-009              |
| DEC-007 | DEC-009              |
| DEC-008 | DEC-005              |
| DEC-009 | DEC-006, DEC-007     |
| DEC-010 | DEC-009              |
| DEC-011 | DEC-009, DEC-010     |

---

## Maintenance Notes

- A reference is not always a hard dependency; confirm in each DEC's decision and consequences.
- Supersession edges are listed because they affect active-reader routing.
- Update this map when DECs are added, accepted, superseded, or archived.

---

## Version History

| Version | Date       | Change                     |
| ------- | ---------- | -------------------------- |
| 1.0     | 2026-05-12 | Initial DEC dependency map |
