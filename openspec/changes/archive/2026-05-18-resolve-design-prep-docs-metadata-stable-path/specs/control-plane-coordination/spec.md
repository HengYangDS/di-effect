# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Design-Prep Stable Path Metadata Resolutions Preserve Active Directives

Tracked design-prep resolution decisions MUST allow stale docs metadata variants to close as
evidence-only when absorbing them would remove active agent directive stable paths.

#### Scenario: directive-regressing stable-path metadata closes through an exact decision

- GIVEN a retained design-prep terminal entry for `docs/_meta/stable_paths.toml`
- AND the retained variant removes active directive stable paths used by current agent entrypoints
- WHEN a tracked exact-path resolution classifies that path with decision `rejected`
- THEN terminal accounting MUST convert that path to `closed_rejected`
- AND the default triage report MUST keep unrelated docs metadata paths open
- AND the retained design-prep worktree MUST NOT be mutated
