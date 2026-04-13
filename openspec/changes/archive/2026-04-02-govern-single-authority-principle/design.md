# Design: Govern single-authority principle

______________________________________________________________________

## Context

RepoOS already gives the repository a five-plane ontology and a projection contract model, but it
still lacks one explicit record type for governed semantic authority. As a result, the repository
can say that one invariant should have one owner, yet still enforce that idea through scattered
domain-local rules, duplicate policy cleanup, and after-the-fact convergence work.

The compat domain exposed the pattern clearly: a second policy catalog (`compat_imports`) appeared
next to a stronger owner catalog (`compat_capability_authority`). Removing that duplicate fixed one
case, but the repo still had no first-class way to say why the duplicate was structurally wrong.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- make governed single-authority contracts explicit in RepoOS instead of leaving them as prose only
- fail second canonical owner surfaces before merge through an existing proof surface
- give future rule cleanup a principled test for whether a narrower duplicate-authority rule can be
  retired or must remain

**Non-Goals:**

- prove semantic equivalence for every arbitrary duplicate implementation in Python code
- replace domain-specific AST scanners that still detect behavior-level wrappers or raw-import drift
- create a second governance kernel or a parallel workflow around OpenSpec or RepoOS

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - live capability truth under `openspec/specs/<capability>/spec.md`

- Repo-local extensions retained:

  - RepoOS meta inputs under `.config/tooling/repo/meta/`
  - `scripts/generate/generate_repo_ontology_view.py --check` as the existing compiled-view proof
  - domain-specific proof surfaces such as compat wrapper detection when they prove behavior beyond
    the structural single-authority model

- Rejected parallel workflow:

  - adding another compat-specific or governance-specific shadow registry outside RepoOS, because
    that would repeat the same duplication pattern the change is trying to remove

______________________________________________________________________

## Decisions

- Add `.config/tooling/repo/meta/authority_contracts.toml` as a first-class RepoOS input.
  Each contract will describe one governed subject, one `owner_path`, optional
  `realization_paths`, optional `derived_paths`, one `exception_policy`, and human-readable notes.
- Keep `owner_path` singular.
  If maintainers believe one subject needs multiple peers, they must either converge on one owner
  catalog or split the subject into separate governed contracts. The model intentionally refuses
  silent multi-owner drift.
- Validate authority contracts inside `repo_ontology.py` and publish them through the compiled JSON
  and Markdown artifacts.
  This keeps enforcement inside the existing RepoOS proof path rather than adding a second proof
  workflow.
- Treat narrower rules as subordinate proofs.
  A domain-specific check remains justified only when it proves something the structural contract
  does not, such as AST-discovered passthrough wrappers or raw-import violations.

______________________________________________________________________

## Risks / Trade-offs

- Risk: the registry adds one more metadata surface to maintain.
  Mitigation: keep the record shape small and align it with the existing RepoOS ontology rather
  than creating a second governance dialect.
- Risk: the first version may cover only high-value authorities.
  Mitigation: that is acceptable because the rule becomes explicit immediately, and additional
  domains can migrate incrementally without changing the abstraction.
- Risk: some old narrow checks remain after this change.
  Mitigation: keep only those that prove behavior-level properties; retire duplicate-catalog rules
  once their authority relation is fully expressed through RepoOS.

______________________________________________________________________

## Migration Plan

- add the authority-contract registry and seed it with the currently most important canonical owner
  surfaces
- extend RepoOS loading, validation, and compiled views to expose and enforce the new contract
- update principle wording and OpenSpec specs so the rule is anchored in both repo-meta and live
  capability truth
- review existing narrow duplicate-authority rules and keep only the ones that still prove
  behavior-level properties outside the structural model

______________________________________________________________________

## Open Questions

- should a later wave require every major governed rule catalog under `.config/tooling/repo/` to be
  represented in `authority_contracts.toml`?
- should a later wave add a registry-driven generic shadow-surface scanner for selected domains once
  the authority coverage is broad enough?
