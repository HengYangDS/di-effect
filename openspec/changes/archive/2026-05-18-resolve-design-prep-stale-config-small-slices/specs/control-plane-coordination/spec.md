# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Design-Prep Stale Config Slices Close Through Exact Decisions

The design-prep terminal accounting layer MUST support exact tracked decisions that close small
config-policy paths when current `dev` already owns the canonical surface or the retained variant
would regress command-plane guidance.

#### Scenario: absorbed config paths map to canonical current surfaces

- GIVEN retained design-prep terminal entries for retired team-template config paths
- AND current `dev` owns the same role-matrix semantics under `.config/tooling/control_plane/team/`
- WHEN tracked exact-path resolutions classify those retained paths with decision `absorbed`
- THEN terminal accounting MUST convert those paths to `closed_absorbed`
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: stale config readmes close as rejected guidance

- GIVEN retained design-prep terminal entries for IDE or lint configuration READMEs
- AND those retained variants point to retired scripts, just aliases, or stale path guidance
- WHEN tracked exact-path resolutions classify those paths with decision `rejected`
- THEN terminal accounting MUST convert those paths to `closed_rejected`
- AND unrelated config-policy paths MUST remain queued
- AND the retained design-prep worktree MUST NOT be mutated
