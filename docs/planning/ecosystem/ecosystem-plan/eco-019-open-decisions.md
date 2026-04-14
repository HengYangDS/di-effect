---
Status: stable
Date: 2026-04-14
---

# Open Decisions

- **Status**: Active
- **Last Updated**: 2026-04-13
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../eco-001-ecosystem-plan.md)

1. Environment substrate replacement:
   current direction is to reject `mise + .envrc` as the repo authority and evaluate `pixi` as the
   sole authoritative replacement candidate after bootstrap residue retirement. See
   [Modern Tooling Replacement Matrix](../eco-006-modern-tooling-replacement-matrix.md).
   The current host-env kernel now has explicit lock-sync proof and no implicit `environment.yml`
   dependency side effects, so any replacement candidate must subsume that exact authority shape.
