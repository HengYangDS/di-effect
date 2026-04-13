# Design: Refactor Internal Import Contracts To Typed Boundary Relations

______________________________________________________________________

## Context

`check_internal_imports.py` currently bundles three concerns:

1. package code imports must be declared in `pyproject.toml`,
1. non-package surfaces must obey static import boundaries, and
1. core semantic internals must not leak outside allowed paths.

The implementation expresses repository direction through a global layer matrix in
`.config/tooling/repo/internal_imports.toml`, plus path-level package allowlists and a sync script
that re-derives those allowlists from the current AST. That design now conflicts with current truth:

- package-to-package direction already lives in `assembly_dependency_contracts.toml`,
- repo-wide direction is no longer defined as one package-tier ladder,
- RepoOS already defines the canonical asset kinds and surface roles needed to type non-package
  source scopes.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Separate package import declaration enforcement from non-package import boundary enforcement.
- Remove the duplicate package-tier matrix from `internal_imports`.
- Bind non-package boundary contracts to RepoOS asset kinds, surface roles, and typed source scope
  IDs.
- Eliminate sync-generated path allowlists so the contract stays explicitly authored SSOT.
- Keep compatibility wrappers while making the new canonical surfaces explicit.

**Non-Goals:**

- Replace `assembly_dependency_contracts` as the package dependency authority.
- Introduce a full repository catalog of every proof, narrative, action, or shell instance.
- Change runtime dynamic-import patterns or plugin loading semantics.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change refactor-internal-imports-relation-contracts`
  - `openspec instructions proposal --change refactor-internal-imports-relation-contracts --json`
  - `openspec instructions specs --change refactor-internal-imports-relation-contracts --json`
  - `openspec instructions design --change refactor-internal-imports-relation-contracts --json`
  - `openspec instructions tasks --change refactor-internal-imports-relation-contracts --json`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - canonical boundary policy under `.config/tooling/repo/`
  - RepoOS validation through `repo_ontology.py`
  - compatibility wrappers for `internal_imports` policy and check entrypoints

- Rejected parallel workflow:

  - keeping the old `internal_imports.toml` layer matrix was rejected because it duplicates package
    dependency truth and reintroduces repo-wide tier semantics
  - keeping sync-generated path allowlists was rejected because it makes canonical policy a derived
    view of the current implementation
  - introducing a second giant repo catalog for every source scope was rejected because this change
    only needs stable typed source scopes for boundary enforcement, not a new monolithic control
    plane

______________________________________________________________________

## Decisions

- Decision: split the overloaded `internal_imports` gate into `package import contracts` and
  `import boundary contracts`.
  Rationale: package declaration consistency and non-package static direction are different
  invariants and belong to different capability owners.
- Decision: use `assembly_dependency_contracts` as the only package-to-package direction authority.
  Rationale: package isolation already has a canonical dependency contract. Repeating that matrix in
  a second policy guarantees drift.
- Decision: create one canonical `import_boundary_contracts` policy for non-package surfaces only.
  Rationale: `tests/`, `examples/`, `scripts/`, and `tools/` need explicit static import contracts,
  but packages do not need a second path-based ontology once assembly dependency contracts exist.
- Decision: bind each non-package source scope to RepoOS asset kinds and surface roles.
  Rationale: source scopes should be typed as `ProofSet`, `Narrative`, `Action`, or
  `EnvironmentShell` instead of anonymous folder buckets.
- Decision: remove the sync-generated path allowlist workflow.
  Rationale: authored contracts are canonical; generated allowlists are projections and should not
  own policy truth.
- Decision: preserve legacy `internal_imports` module and script entrypoints as compatibility
  wrappers.
  Rationale: this batch changes canonical names and semantics but should not break downstream
  callers abruptly.

______________________________________________________________________

## Risks / Trade-offs

- Risk: package import checks may appear duplicated with `assembly_dependency_contracts`.
  Mitigation: keep the responsibilities explicit. `assembly_dependency_contracts` governs allowed
  declared edges; `package import contracts` governs whether actual imports are declared.
- Risk: source-scope IDs for non-package surfaces are currently local to this policy.
  Mitigation: keep the IDs typed and validated against RepoOS, but avoid inventing a new global
  scope catalog until another invariant requires it.
- Risk: compatibility wrappers may preserve old names longer than ideal.
  Mitigation: switch all canonical docs, `run_policy` labels, and inventories to the new names in
  the same batch.

______________________________________________________________________

## Migration Plan

- Add the new OpenSpec delta specs and tasks for package import contracts and typed boundary
  relations.
- Introduce `.config/tooling/repo/import_boundary_contracts.toml` and a strict loader validated
  against RepoOS asset kinds and surface roles.
- Split `check_internal_imports.py` into canonical `check_package_import_contracts.py` and
  `check_import_boundary_contracts.py`, then turn `check_internal_imports.py` into a compatibility
  wrapper.
- Remove `sync_internal_imports_policy.py` from canonical policy flow and update `run_policy`,
  config layout, docs, and tests.
- Run targeted unit tests and OpenSpec validation, then archive the change once live specs are in
  sync.

______________________________________________________________________

## Open Questions

- Should package import contracts eventually move from assembly-level checking to module-level
  checking once `Module` IDs become operational in RepoOS?
- Should `examples/` eventually split into multiple typed narrative scopes instead of one root
  source scope once example governance becomes explicit?
