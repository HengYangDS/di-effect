# repo-ontology-governance Specification

______________________________________________________________________

## Purpose

Tracked governance for repo-wide asset identity, canonical plane mapping, and ontology ownership.

______________________________________________________________________

## Requirements

### Requirement: Repo Asset Identity Is Typed And Path-Independent

The repository MUST assign canonical identity through typed asset IDs and declared asset kinds rather than through raw filesystem paths alone.

#### Scenario: Asset identity survives path reorganization

- GIVEN a package, tool shell, proof set, document, or resource pack moves within its governed surface
- WHEN maintainers reconcile the repo control plane
- THEN the asset MUST retain its canonical typed ID
- AND the path change MUST be treated as storage relocation rather than identity replacement

#### Scenario: Paths remain required storage coordinates

- GIVEN automation resolves an asset from the repo control plane
- WHEN it materializes the current location of that asset
- THEN it MUST be able to discover the current canonical path
- AND that path MUST remain a derived storage attribute instead of the asset identifier itself

### Requirement: Repo-Wide Meta Plane Stays Separate From Domain Control Planes

The repository MUST place repo-wide ontology and projection inputs under
`.config/tooling/repo/meta/` and MUST keep domain-specific control planes authoritative only for
their own domains.

#### Scenario: principle and vocabulary registries stay repo-meta truth

- GIVEN repository governance needs canonical principle, terminology, or translation metadata for
  non-doc invariants
- WHEN the governance kernel, proof inventory, or derived reporting surfaces resolve that metadata
- THEN they MUST load `.config/tooling/repo/meta/principles.toml` and
  `.config/tooling/repo/meta/vocabulary.toml` as repo-meta truth
- AND downstream docs, reports, schemas, and telemetry MAY project those registries but MUST NOT
  become the canonical owner surface

### Requirement: Top-Level Surfaces Map To Stable Repo Planes

The repository MUST classify governed top-level surfaces as `Truth`, `Rule`, `Realization`, `Proof`, or `State` before any derived package, workflow, or documentation grouping is applied.

#### Scenario: Canonical plane mapping stays single-valued

- GIVEN a maintainer classifies [`openspec/specs/`](../README.md),
  [`.config/tooling/repo/meta/README.md`](../../../.config/tooling/repo/meta/README.md),
  [`packages/`](../../../packages/), [`tests/`](../../../tests/), and `var/`
- WHEN the repo ontology is evaluated
- THEN those surfaces MUST resolve respectively to `Truth`, `Rule`, `Realization`, `Proof`, and `State`
- AND no governed surface MUST have more than one canonical plane assignment at the same time

#### Scenario: Derived groupings do not replace canonical planes

- GIVEN a portal, report, or generated architecture view groups multiple surfaces together
- WHEN maintainers inspect the resulting grouping
- THEN the grouping MUST remain a derived projection only
- AND the underlying canonical plane assignment MUST remain unchanged

### Requirement: Derived Projections Never Become Canonical Truth

The repository MUST treat catalogs, architecture renderings, indexes, manifests, and generated views as derived projections that can be rebuilt from canonical sources.

#### Scenario: Generated view conflicts with canonical input

- GIVEN a generated catalog, architecture diagram, or manifest conflicts with canonical repo-ontology inputs
- WHEN maintainers evaluate the conflict
- THEN the canonical inputs MUST remain authoritative
- AND the derived view MUST be regenerated or corrected instead of promoted to truth

#### Scenario: One invariant owns many projections

- GIVEN one canonical owner surface drives more than one human or machine view
- WHEN the repository publishes those views
- THEN each view MUST be derivable from the same owner inputs
- AND the repository MUST NOT duplicate that invariant across multiple canonical projection files

### Requirement: Import Boundary Policies Bind To Typed Source Scopes

The repository MUST bind non-package static import boundary policy rows to RepoOS asset kinds,
surface roles, and typed source scope IDs so path prefixes remain storage coordinates instead of
semantic owners.

#### Scenario: Non-package source scope contract stays RepoOS-aligned

- GIVEN a boundary contract row for [`tests/`](../../../tests/), [`examples/`](../../../examples/),
  [`scripts/`](../../../scripts/README.md), or [`tools/`](../../../tools/README.md)
- WHEN repository policy loads that row
- THEN the row MUST declare a typed source scope ID with the correct RepoOS asset-kind prefix
- AND the declared source surface role MUST be valid for that asset kind in RepoOS

#### Scenario: Package direction does not duplicate source-scope metadata

- GIVEN a package-to-package static import edge
- WHEN repository policy evaluates the edge
- THEN the source assembly identity MUST resolve from the package assembly itself
- AND the repository MUST NOT duplicate that package direction in a second global layer matrix

### Requirement: Assembly-Internal Dependency Policies Bind To Typed Module Identities

The repository MUST bind assembly-internal dependency contract rows to RepoOS `Module` IDs plus
owning `Assembly` IDs so intra-assembly structure stays typed when paths or package shapes change.

#### Scenario: Module contract row stays RepoOS-aligned

- GIVEN a canonical module dependency contract row
- WHEN repository policy loads that row
- THEN the row MUST declare a `mod:` source scope ID and `pkg:` owning assembly ID
- AND every allowed dependency target MUST resolve to another `mod:` ID inside that same assembly

#### Scenario: Module identity survives internal reorganization

- GIVEN maintainers move files between governed directories inside one assembly
- WHEN they keep the same module-scope identity and update owned paths
- THEN the repository MUST treat that as internal storage relocation instead of semantic
  replacement
- AND downstream proofs MUST continue to resolve the contract through the stable typed IDs

#### Scenario: MCP entrypoints consume repo helpers through declared module scopes

- GIVEN [`mcp/cli.py`](../../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py)
  or [`mcp/__main__.py`](../../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/__main__.py)
  need repo-root, PYTHONPATH, or local work-provider runtime probe helpers
- WHEN maintainers wire those helpers into MCP entrypoints
- THEN the entrypoints MUST consume them through declared MCP runtime adapter modules instead of
  undeclared direct imports from repo-support or work-tracking helpers
- AND [`module_dependency_contracts.toml`](../../../../../.config/tooling/repo/module_dependency_contracts.toml)
  MUST classify repo-owned inventory loaders such as
  `di_effect_tooling.repo.runbook_registry_inventory` under a declared typed module scope
- AND the module dependency contract check MUST pass without undefined same-assembly target scopes
  for those MCP surfaces

### Requirement: Semantic Compatibility Surfaces Bind To Canonical Imports And Active Retirement Changes

The repository MUST treat semantic compatibility-surface modules as temporary alias surfaces bound
to a canonical import, bounded sunset, public migration notice, active OpenSpec retirement change,
and explicit legacy-import allowlist rather than as open-ended naming exceptions.

#### Scenario: compatibility-surface policy row declares lifecycle metadata

- GIVEN a semantic identifier review policy row with `decision = "compatibility_surface"`
- WHEN repository policy loads that row
- THEN the row MUST declare `candidate`, `canonical_import`, `owner`, `sunset`, `notice_path`, `change_slug`, and `allowed_legacy_import_paths`
- AND `change_slug` MUST resolve to an active change directory under `openspec/changes/<slug>/`

#### Scenario: shim retirement removes the exception instead of freezing legacy precedent

- GIVEN maintainers remove a compatibility-surface module after downstream migration completes
- WHEN they retire the linked shim and close the linked change
- THEN the compatibility-surface policy row MUST be removed
- AND the canonical import MUST remain the only live semantic owner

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

### Requirement: RepoOS Contract Policy Loaders Reuse Shared Typed-Binding Helpers

RepoOS-aligned policy loaders MUST reuse one canonical helper layer for normalized string
extraction, typed asset-kind binding validation, and prefixed-id parsing so contract semantics do
not drift across policy surfaces.

#### Scenario: RepoOS policy loaders share one binding helper layer

- GIVEN action-profile, assembly-dependency, and import-boundary policy loaders
- WHEN those loaders validate RepoOS asset kinds, surface roles, and typed IDs
- THEN they MUST call the same shared helper layer for those invariants
- AND the accepted typed bindings MUST remain semantically equivalent across those loaders

#### Scenario: helper extraction preserves field-specific diagnostics

- GIVEN a RepoOS-aligned policy row fails validation after helper extraction
- WHEN the loader raises its diagnostic
- THEN the error MUST still identify the offending field
- AND strict validation semantics MUST NOT be weakened only to deduplicate helper logic
