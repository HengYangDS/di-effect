---
Status: stable
Date: 2026-04-14
---

# Versioning and Release

- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

Recommended approach:

- Unified version across packages in early phases.
- Allow independent versions after stability.

Release flow:

1. Lint and type check per package.
1. Unit tests per package.
1. Integration tests for tier 3+ packages.
1. Publish core first, then extensions.
