# Proposal: Govern single-authority principle

______________________________________________________________________

## Why

The repository already says "one invariant, one owner, many derived projections", but that rule
still lives mostly as prose. RepoOS can classify planes and projections, yet it cannot model a
governed semantic authority as a first-class contract. That gap lets drift come back as duplicate
policy catalogs, second owner surfaces, or parallel implementation shells that are cleaned up only
after a domain-specific rule notices them.

The retired `compat_imports` catalog was one symptom, not the underlying defect. This change hardens
the more fundamental rule: a governed subject may have exactly one canonical owner surface, while
every other declared surface in scope must be a subordinate realization, a rebuildable projection,
or an explicit centrally governed exception.

______________________________________________________________________

## What Changes

In scope:

- add a repo-meta authority contract registry that maps governed subjects to one canonical owner
  surface, optional owner realization paths, and derived-only projections
- extend RepoOS loading, validation, and compiled views so duplicate owner surfaces or
  owner-versus-derived ambiguity fail deterministically
- seed the new authority registry with current high-value governed subjects such as repo-meta
  principle truth, repo-meta vocabulary truth, and compat capability authority
- document which narrower duplicate-authority rules are now subsumed by the new contract layer and
  which domain-specific proof checks still remain necessary

Out of scope:

- generic AST-level detection of every semantic duplicate implementation in the repository
- retiring every domain-specific wrapper or shadow-surface check in the same change
- redesigning OpenSpec capability ownership, DocOS domain ownership, or work-tracking provider
  semantics beyond the shared single-authority principle

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: change=RepoOS meta MUST publish governed authority contracts that
  assign exactly one canonical owner surface per governed subject and classify all other declared
  surfaces as owner realization or derived projection only; facet:lifecycle=authoring,validation;
  facet:surface=schema,docs; facet:consumer=human,agent; facet:authority=repo-local
- `proof-baseline`: change=the RepoOS compiled-view proof MUST fail duplicate canonical authority
  surfaces and owner-versus-derived authority ambiguity before policy merge;
  facet:lifecycle=validation; facet:surface=cli,schema; facet:consumer=human,agent;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/meta/README.md`
  - `.config/tooling/repo/meta/principles.toml`
  - `.config/tooling/repo/meta/authority_contracts.toml`
  - `.config/tooling/repo/meta/authority_contracts.toml.meta.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/repo_ontology.py`
  - `scripts/generate/generate_repo_ontology_view.py`
  - `tests/unit/di_effect_tooling/test_repo_ontology.py`
  - `tests/unit/scripts/test_generate_repo_ontology_view.py`
  - `openspec/specs/repo-ontology-governance/spec.md`
  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - RepoOS compiled artifacts will gain authority-contract sections and will fail if a governed
    subject declares more than one canonical owner surface.
  - Existing narrow checks are not all retired immediately; domain-specific scanners that detect
    undeclared wrappers or duplicate realizations may still remain until equivalent generic proof
    exists.
