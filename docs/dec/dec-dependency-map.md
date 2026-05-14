---
Status: stable
Date: 2026-05-12
---

# DEC Dependency Map

- **Status**: Active
- **Last Updated**: 2026-05-12
- **Reference map**: [DEC Index](dec-index.md)

This map lists DEC-to-DEC references for impact analysis. It is a navigation aid, not a replacement
for the decision text inside each DEC.

---

## Reference Map

<!-- decision-dependency-map:begin -->

| DEC                                                                                        | References (DEC IDs) |
| ------------------------------------------------------------------------------------------ | -------------------- |
| [DEC-001](accepted/dec-001-open-spec-governance.md)                                        | DEC-008              |
| [DEC-002](archive/dec-002-architecture-tooling-structurizr.md)                             | DEC-003              |
| [DEC-003](accepted/dec-003-architecture-tooling-likec4.md)                                 | DEC-002              |
| [DEC-004](accepted/dec-004-architecture-checks-python.md)                                  | -                    |
| [DEC-005](archive/dec-005-superseded-sdd-tooling-selection.md)                             | DEC-008              |
| [DEC-006](archive/dec-006-enterprise-agentic-control-plane.md)                             | DEC-009              |
| [DEC-007](archive/dec-007-provider-boundary-and-single-master-enforcement.md)              | DEC-009              |
| [DEC-008](accepted/dec-008-openspec-only-sdd-toolchain.md)                                 | DEC-005              |
| [DEC-009](accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md)    | DEC-006, DEC-007     |
| [DEC-010](accepted/dec-010-whole-repo-structural-compression-and-reuse-first-execution.md) | DEC-009              |
| [DEC-011](accepted/dec-011-single-command-plane-and-directive-driven-convergence.md)       | DEC-009, DEC-010     |

<!-- decision-dependency-map:end -->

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
