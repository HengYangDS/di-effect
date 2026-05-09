# Package Isolation Specification

---

## Purpose

Package shape, package boundaries, and isolated dependency contracts.

---

## Requirements

### Requirement: Package Isolation

Each package under [`packages/`](../../../packages/) MUST remain independently installable with
explicit dependency declarations, repository architecture truth MUST treat packages as realization
assemblies or modules rather than as the sole owner of repo-wide semantics, and package code imports
MUST stay aligned with declared package metadata and canonical assembly dependency contracts.

#### Scenario: Standalone install still works

- GIVEN a package such as `di-effect-core`
- WHEN it is installed in an empty virtualenv via `pip install .`
- THEN the installation MUST succeed without requiring undeclared sibling packages
- AND package isolation MUST continue to be validated through explicit dependency declarations

#### Scenario: Package code imports stay declared and contract-permitted

- GIVEN package source code imports an internal sibling assembly
- WHEN repository validation inspects the package source tree
- THEN the imported assembly MUST be declared in the package metadata
- AND the declared edge MUST remain permitted by the canonical assembly dependency contracts

#### Scenario: Package-internal module edges stay contract-permitted

- GIVEN package source code imports another module from the same governed assembly
- WHEN repository validation inspects the assembly source tree
- THEN the source and target MUST resolve through the owning assembly plus typed RepoOS `Module`
  identities
- AND the internal edge MUST remain permitted by the canonical module dependency contracts

#### Scenario: Package reshaping preserves repo ontology

- GIVEN maintainers split, merge, or rename a package to better fit the repo ontology
- WHEN the control plane and proofs are updated
- THEN the package path MAY change without redefining the canonical owner of the underlying
  capability or asset
- AND migration MUST be validated through declared assembly or module identities plus proof
  contracts instead of path folklore alone

### Requirement: Runtime Dependency Metadata Uses One Canonical Entry Per Requirement Name

Package runtime dependency metadata MUST keep exactly one canonical dependency entry for each
requirement name unless distinct markers or extras make multiple variants semantically necessary.

#### Scenario: duplicate runtime dependency without distinct semantics is removed

- GIVEN a package `pyproject.toml` lists the same requirement name more than once with identical
  semantics
- WHEN package metadata is normalized or reviewed
- THEN the duplicate entry MUST be removed
- AND the remaining entry MUST stay in the formatter-owned canonical position

#### Scenario: distinct marker variants remain allowed

- GIVEN a package dependency uses the same requirement name with different Python-version markers
- WHEN package metadata is normalized or reviewed
- THEN the marker-distinct variants MAY remain
- AND the ordering MUST continue to follow the canonical pyproject layout rules

### Requirement: Governed Multi-File Concepts Own One Namespace

Governed library code MUST model one multi-file concept through one owned subpackage namespace
rather than through sibling prefix-family modules in the same directory.

#### Scenario: multi-file concept replaces prefix-family siblings with one namespace

- GIVEN a governed library concept has been split across multiple responsibility files
- WHEN maintainers touch or migrate that concept
- THEN the concept MUST live under `<concept>/`
- AND sibling modules named `<concept>_<role>.py` MUST not remain the steady-state structure for
  that concept
- AND responsibility modules such as `api.py`, `loading.py`, `validation.py`, `types.py`, or
  `_shared.py` MUST live inside the owned namespace

#### Scenario: package boundary stays declaration-only

- GIVEN a governed multi-file concept owns a subpackage namespace
- WHEN maintainers expose public imports for that concept
- THEN `<concept>/__init__.py` MUST remain boundary-only with `__all__ = []`
- AND callers MUST import concrete submodules such as `<concept>.api` or other explicit modules
- AND package-root symbol re-exports MUST not become the public surface

### Requirement: Assembly Dependency Contract Interfaces Stay Canonical

Package isolation validation MUST expose one canonical assembly dependency contract policy interface
and one canonical gate entrypoint. Retired tier-dependency aliases MUST not remain as the
steady-state public surface.

#### Scenario: package boundary validation uses canonical naming only

- GIVEN package boundary validation is executed from repo-local policy gates or operator docs
- WHEN maintainers resolve the governing policy module or gate entrypoint
- THEN they MUST use the canonical assembly dependency contract surfaces
- AND retired tier-dependency alias modules, scripts, and environment-variable names MUST not be
  required

#### Scenario: obsolete compatibility residue is removed from active governance surfaces

- GIVEN active docs, release notes, or lint baselines describe package boundary validation
- WHEN maintainers update or validate the repo
- THEN those active surfaces MUST refer to assembly dependency contracts instead of tier
  dependencies
- AND deleted alias tests or modules MUST not remain in active lint baselines

### Requirement: Worker-Fabric Concepts Live In Worker-Owned Namespaces

Governed orchestration code MUST place durable worker-fabric concepts under worker-owned namespaces
instead of placing them under external platform-adapter namespaces.

#### Scenario: Temporal worker-domain helper moves out of platform adapters

- GIVEN a `di-effect-orchestration` module defines Temporal workflow names, retry policy, schedule
  metadata, or runtime-fact normalization for the governed repo runtime
- WHEN maintainers assign that module to a package family
- THEN it MUST live under a worker-owned namespace such as `di_effect_orchestration.workers`
- AND it MUST NOT stay in a namespace reserved for external platform adapters

#### Scenario: consumers import the worker namespace directly without alias residue

- GIVEN tracked scripts, tests, or runtime loaders need the Temporal worker-domain helper
- WHEN maintainers update those imports
- THEN they MUST import the worker-owned namespace directly
- AND the repository MUST NOT keep a forwarding alias module only to preserve the previous adapter
  namespace
