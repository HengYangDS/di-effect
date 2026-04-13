# Delta for repo-ontology-governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Repo Meta Authority Contracts Keep Governed Subjects Single-Sourced

The repository MUST publish repo-meta authority contracts that bind each governed subject to exactly
one canonical owner surface, optional subordinate realization paths, derived-only projection paths,
and one exception policy.

#### Scenario: governed subject resolves to one canonical owner surface

- GIVEN RepoOS loads the tracked authority contract registry
- WHEN it validates one governed subject
- THEN that subject MUST declare exactly one `owner_path`
- AND `owner_path` MUST resolve to a declared RepoOS surface
- AND no second governed subject MAY claim the same `owner_path` as its canonical owner surface

#### Scenario: derived paths cannot become owner truth

- GIVEN a governed subject declares one or more `derived_paths`
- WHEN RepoOS validates the authority contracts
- THEN each derived path MUST resolve to a declared RepoOS surface
- AND no derived path MAY also be another governed subject's `owner_path`
- AND derived paths MUST remain subordinate outputs rather than parallel owner surfaces

#### Scenario: realization paths stay subordinate to one owner contract

- GIVEN a governed subject declares one or more `realization_paths`
- WHEN RepoOS validates the authority contracts
- THEN each realization path MUST resolve to a declared RepoOS surface
- AND realization paths MUST remain attached to the same governed subject instead of becoming a
  second owner contract by implication
