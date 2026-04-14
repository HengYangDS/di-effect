# Proposal: Multi-Agent Coordination Phases 4-6

---

## Why

As the monorepo evolves with multiple agents working concurrently, manual git coordination and inconsistent telemetry become primary bottlenecks.

- Phase 4 (Git Automation + Safety) ensures agents can work on separate tasks without stepping on each other's toes.
- Phase 5 (Cross-Provider Compatibility) ensures that agents from different providers (e.g., Junie, JetBrains-based, external) can share task metadata without path-delimiter or JSON errors.
- Phase 6 (Testing + Hardening) delivers the necessary integration tests to prove that the coordination logic is robust under heavy contention.

---

## What Changes

In scope:
- Default `branch_strategy=agent` in `di_effect_cli.agents`.
- Implement `git.lock` serialization for agentic commits.
- Implement path normalization for cross-platform forward-slash consistency.
- Standardize JSONL output for autopilot telemetry.
- Add integration tests for claim overlap and stale takeover.

Out of scope:
- Full decommissioning of manual git coordination (keep as a fallback).
- Third-party agent SDK integration in this slice.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=implement automated git safety, cross-provider compatibility, and hardened integration testing; subject=git-automation-safety; reuse=extend; facet:lifecycle=runtime; facet:surface=cli; facet:consumer=agent,human; facet:authority=repo-local
