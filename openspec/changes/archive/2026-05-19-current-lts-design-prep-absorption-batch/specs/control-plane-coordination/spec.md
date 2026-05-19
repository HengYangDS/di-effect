# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Design-Prep Owner-Surface Design Facts Close Through Filtered Resolutions

The design-prep terminal accounting layer MUST support filtered tracked resolution batches that
close current-LTS owner-surface design facts without mutating the retained design-prep worktree or
closing implementation candidate slices.

#### Scenario: operations design facts close as absorbed evidence

- GIVEN retained design-prep terminal entries under `docs/operations/`
- AND those entries are classified as `useful_design_fact`
- AND those entries do not require OpenSpec
- WHEN tracked filtered prefix resolutions are applied
- THEN terminal accounting MUST convert those entries to `closed_absorbed`
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: OpenSpec rules and skills design facts close through live owner surfaces

- GIVEN retained design-prep terminal entries under `openspec/`, `rules/`, or `skills/`
- AND those entries are classified as `useful_design_fact`
- AND those entries require OpenSpec
- WHEN tracked filtered prefix resolutions are applied
- THEN terminal accounting MUST convert those entries to `closed_absorbed`
- AND live specs, rules, and skills MUST remain the current authority
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: py36 implementation candidates remain queued

- GIVEN retained design-prep terminal entries under `packages/` or `tests/`
- AND those entries are classified as `py36_compatible_candidate`
- WHEN design-fact owner-surface resolutions are applied
- THEN those implementation candidate entries MUST NOT match the design-fact resolutions
- AND the slice queue MUST keep them visible for post-LTS proofed implementation work
