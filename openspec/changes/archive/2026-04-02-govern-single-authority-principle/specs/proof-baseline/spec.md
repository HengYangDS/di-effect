# Delta for proof-baseline

______________________________________________________________________

## ADDED Requirements

### Requirement: RepoOS Proof Rejects Authority Shadowing

The RepoOS compiled-view proof MUST fail when repo-meta authority contracts introduce a second
canonical owner surface or blur the boundary between owner, realization, and derived projection
paths.

#### Scenario: duplicate canonical owner surface fails RepoOS proof

- GIVEN the tracked authority contract registry assigns the same `owner_path` to more than one
  governed subject
- WHEN `python -m scripts.generate.generate_repo_ontology_view --check` evaluates RepoOS
- THEN the proof MUST fail
- AND the failure MUST identify the duplicated owner surface

#### Scenario: derived path shadowing an owner surface fails RepoOS proof

- GIVEN one governed subject lists a path under `derived_paths`
- AND another governed subject uses that same path as `owner_path`
- WHEN the RepoOS compiled-view proof runs
- THEN the proof MUST fail
- AND maintainers MUST converge the path back to either owner or derived status before merge
