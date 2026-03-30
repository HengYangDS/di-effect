# repo-ontology-governance Specification

---

## Purpose

Tracked governance for repo-wide asset identity, canonical plane mapping, and ontology ownership.

---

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
[`.config/tooling/repo/meta/README.md`](../../../.config/tooling/repo/meta/README.md) and MUST keep
domain-specific control planes authoritative only for their own domains.

#### Scenario: DocOS remains authoritative for docs-domain governance only

- GIVEN a documentation asset under [`docs/`](../../../docs/README.md)
- WHEN DocOS classifies or validates that asset
- THEN [`docs/_meta/`](../../../docs/_meta/) MUST remain the authoritative documentation-domain
  control plane
- AND non-document assets MUST NOT use [`docs/_meta/`](../../../docs/_meta/) as their canonical
  metadata owner

#### Scenario: Repo meta governs non-doc surfaces

- GIVEN a package, proof surface, action script, environment shell, or resource pack outside
  [`docs/`](../../../docs/README.md)
- WHEN automation needs canonical repo-wide ontology metadata
- THEN it MUST resolve that metadata from
  [`.config/tooling/repo/meta/README.md`](../../../.config/tooling/repo/meta/README.md) or a
  compiled view derived from it
- AND domain control planes MAY consume that metadata only as downstream projections where needed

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
