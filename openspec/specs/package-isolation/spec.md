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

#### Scenario: Package reshaping preserves repo ontology (Fold: collections & text)

- GIVEN `di-effect-stdlib (collections.bidict)` (bidict) and `di-effect-stdlib (text)` (inflection,
  humanize) were thin shells.
- WHEN their residue is fully absorbed into `di-effect-stdlib`.
- THEN the original packages MUST be removed from the active package set.
- AND `di-effect-stdlib` MUST declare the absorbed dependencies as optional capability extras.
- AND internal dependency contracts MUST be updated to remove the erased assemblies.

#### Scenario: package pyproject metadata follows canonical formatter order

- GIVEN a package `pyproject.toml` declares internal package dependencies
- WHEN maintainers update package metadata or prepare a strict push proof
- THEN the package pyproject file MUST match the canonical package pyproject formatter output
- AND dependency membership and version floors MUST remain unchanged unless the task explicitly owns
  a dependency contract change

#### Scenario: strict push package imports match assembly contracts

- GIVEN a package declares and imports an internal runtime dependency
- WHEN strict publication proof evaluates assembly dependency and package import contracts
- THEN the assembly contract MUST allow that internal dependency or the package metadata/imports
  MUST be changed together
- AND the package import contract MUST pass without relying on publication bypass flags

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

### Requirement: Declaration-Only Package Roots Use Concrete Import Callers

Active documentation examples and tests MUST import public symbols from the concrete module declared
by the public import contract when the package root is declaration-only.

#### Scenario: computation examples use the concrete module

- GIVEN `di_effect_core.computation` is a declaration-only package root
- WHEN docs or tests import `Computation`
- THEN they MUST import it from `di_effect_core.computation.core`
- AND the repository MUST NOT add a package-root alias to preserve the old import shape

### Requirement: Release Train Metadata Advances Atomically

Tracked package release metadata MUST advance as one release train. A release version bump MUST keep
the repo-root tooling version, all package versions, internal package dependency floors, generated
package requirements, root changelog, release notes, release hub, and generated DocOS release
indexes aligned to the same semantic version.

#### Scenario: package versions and dependency floors align

- GIVEN maintainers cut release `X.Y.Z`
- WHEN release metadata is updated
- THEN the repo-root tooling version MUST be `X.Y.Z`
- AND each tracked package version MUST be `X.Y.Z`
- AND internal package dependency floors MUST be aligned to `>=X.Y.Z`
- AND package requirements generated from package metadata MUST reflect those floors

#### Scenario: release history surfaces align

- GIVEN maintainers cut release `X.Y.Z`
- WHEN release documentation is prepared
- THEN `CHANGELOG.md` MUST include the `X.Y.Z` release section
- AND `docs/operations/release/release-notes-vX.Y.Z.md` MUST exist
- AND the release hub and generated DocOS catalog surfaces MUST include the release notes

### Requirement: Package Data Layout Rejects Forbidden Module Directories

Package data-layout checks MUST reject tracked forbidden non-package directory names under package
module roots while preserving existing package-root release-history constraints.

#### Scenario: tracked forbidden module directory is reported

- GIVEN the package data-layout policy declares forbidden directory names
- AND a tracked file exists below a forbidden non-package directory under a package module root
- WHEN package data-layout issues are collected
- THEN the check MUST report the forbidden directory
- AND other applicable package payload findings MAY still be reported

#### Scenario: Python package directories may use the same name

- GIVEN a forbidden directory name also appears as a Python package directory with tracked
  `__init__.py`
- WHEN package data-layout issues are collected
- THEN the check MUST NOT report that Python package directory as forbidden

#### Scenario: untracked forbidden module directory is ignored

- GIVEN a forbidden directory exists only as untracked local state
- WHEN package data-layout issues are collected against tracked paths
- THEN the check MUST NOT report that directory

#### Scenario: release-history root-file constraints remain authoritative

- GIVEN a historical policy variant removed package-root release-history forbidden-file fields
- WHEN the package data-layout policy is validated
- THEN current `forbidden_root_files` and `forbidden_root_file_stems` constraints MUST remain
  tracked and executable

### Requirement: Python 3.12 Epoch Retires Forwarding Package Boundaries

After the Python 3.12 epoch switch, shared runtime helpers MUST live under their canonical owning
packages. The repository MUST NOT keep removed forwarding packages as active packages, dependencies,
or import targets.

#### Scenario: canonical packages own migrated runtime helpers

- GIVEN runtime helper implementations are still required after the Python 3.12 epoch switch
- WHEN package imports and package metadata are inspected
- THEN callers MUST import those helpers from their canonical owning package
- AND no active package MUST depend on removed forwarding packages
- AND no active Python module MUST import removed compatibility namespaces
- AND active package metadata MUST declare the terminal Python 3.12-3.14 support window rather than
  a removed-runtime compatibility range

### Requirement: Package Topology Serves The DI-Effect Kernel Grammar

Logical and physical package organization MUST be derived from the repository kernel grammar rather
than from historical location, technology family, provider brand, or command convenience. Package
placement MUST preserve the authority chain from subject to contract, IR, transition,
`EffectProgram`, handler environment, evidence, and Chronicle.

#### Scenario: semantic code lands in the package that owns the subject

- GIVEN maintainers add or migrate repository governance, capability, policy, evidence, Chronicle,
  surface, adapter, or automation code
- WHEN the code owns semantic decisions rather than presentation, provider translation, or
  automation mechanics
- THEN it MUST land in the package that owns that semantic subject or in shared contracts/core when
  it is genuinely substrate
- AND `di-effect-tooling`, `di-effect-cli`, `di-effect-surface`, or `di-effect-adapters` MUST NOT
  retain semantic ownership only because the historical implementation lived there

#### Scenario: physical package moves preserve kernel authorities

- GIVEN maintainers split, merge, move, or delete package modules
- WHEN package topology changes are proposed
- THEN the proposal MUST identify the source subject, target package owner, contract and IR
  authority, runtime effect boundary, proof closure, and deleted residue surface
- AND package moves MUST update package metadata and import-boundary contracts together
- AND forwarding shells, technology-family staging packages, or compatibility aliases MUST NOT be
  introduced as steady-state topology

#### Scenario: package README guidance rejects local execution dialects

- GIVEN a package README, package placement rule, or package metadata rationale describes where new
  code belongs
- WHEN the code belongs to a terminal implementation path
- THEN the guidance MUST route declarations to contracts, execution semantics to DI-Effect runtime
  owners, provider calls to adapters, invocation shape to surfaces, and automation to tooling
- AND the package description MUST NOT imply that a package may define a parallel execution grammar
  beside `Result`, `Effect`, `Computation`, injected handler environments, evidence, and Chronicle

### Requirement: Package Topology Convergence Uses Core Grammar

Package topology convergence MUST use the active physical package role matrix and DI-Effect kernel
grammar before adding packages, moving modules, splitting assemblies, merging assemblies, or
claiming that a package owns terminal runtime behavior. Proposed package topology changes MUST be
expressible as machine-checkable convergence records before files move.

#### Scenario: package moves name semantic owner and deletion target

- GIVEN maintainers propose to move, split, merge, or delete package modules
- WHEN the change affects runtime, governance, capability, policy, evidence, surface, adapter, or
  automation behavior
- THEN the change MUST name the subject id, current package, target package, semantic owner,
  contract or IR owner, effect boundary when runtime behavior is involved, import-boundary update,
  package metadata update, proof command, and deletion target
- AND the change MUST NOT introduce forwarding shells, alias packages, compatibility wrappers, or
  technology-family staging packages as steady-state topology

#### Scenario: governance runtime semantics stay in governance over core services

- GIVEN a governance runtime path scans state, plans transitions, writes evidence, emits events,
  publishes projections, or writes Chronicle candidates
- WHEN maintainers place or migrate that runtime behavior
- THEN semantic governance decisions MUST live in `di-effect-governance` or a shared contract/core
  owner when genuinely substrate
- AND the runtime path MUST lower through `Result`, `Computation` or `EffectProgram`, injected
  handler environment, core `Clock`, core `EventBus`, evidence boundary, and Chronicle boundary
- AND `di-effect-cli`, `di-effect-tooling`, `di-effect-surface`, `di-effect-adapters`, and
  `di-effect-observability` MUST NOT own governance meaning because they initiate, automate,
  project, adapt, or observe it

#### Scenario: surfaces and adapters stay non-semantic

- GIVEN parser shells, MCP tools, API surfaces, hosted-agent bridges, provider SDK clients, or
  provider payload translators need behavior
- WHEN the behavior contains semantic decisions
- THEN the surface or adapter MUST delegate to the subject owner package through a typed contract,
  IR, `Computation`, or `EffectProgram`
- AND provider payloads, CLI callback defaults, MCP resource shapes, or hosted-agent memory MUST NOT
  become the semantic source of truth

#### Scenario: tooling automation does not own repo meaning

- GIVEN docs operations, OpenSpec helpers, package checks, generated registries, formatters, release
  tools, or local automation flows create or update repository artifacts
- WHEN those tools encode decisions about governance, package ownership, capability semantics,
  provider admission, quality meaning, or runtime support
- THEN the semantic decision MUST be represented in specs, contracts, ADRs, blueprints, or owner
  registries outside the tool implementation
- AND `di-effect-tooling` MUST remain the automation mechanism rather than the authority for that
  meaning

#### Scenario: new packages require deletion proof

- GIVEN maintainers propose a new `di-effect-*` package or resurrect a retired package boundary
- WHEN the proposal is reviewed
- THEN it MUST prove that existing owners cannot hold the subject without creating split authority
- AND it MUST name the duplicated owner, wrapper, compatibility surface, or local execution dialect
  that will be deleted
- AND a clean package name, technology family, provider brand, or convenience import path MUST NOT
  be sufficient admission evidence

#### Scenario: package guidance remains agentic and token-lean

- GIVEN package README guidance, subject cards, generated package maps, or agent-facing capsules
  describe where to edit
- WHEN agents or humans use that guidance to localize work
- THEN the guidance MUST name the package role, semantic owner, allowed roots, proof closure, and
  forbidden ownership in bounded form
- AND it MUST reduce repository search scope rather than duplicating package role prose across many
  documents

#### Scenario: package topology convergence record validates move gates

- GIVEN maintainers propose to move, split, merge, or delete package modules
- WHEN the proposal is represented as a package topology convergence record
- THEN the record MUST name subject id, current package, target package, semantic owner, contract or
  IR owner, import-boundary update, package metadata update, proof command, and deletion target
- AND runtime behavior records MUST name effect boundary, injected `Clock`, injected `EventBus`,
  evidence boundary, and Chronicle boundary
- AND the record MUST reject forwarding shells, alias packages, compatibility wrappers, and
  technology-family staging packages as steady-state residue

### Requirement: Package Isolation Specifications Stay Formatter-Stable

Package-isolation specifications MUST remain in repository Markdown formatter output form so full
closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes package-isolation spec structure

- GIVEN a live `package-isolation` OpenSpec specification participates in full closure profile
  validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected package-isolation specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `package-isolation` OpenSpec
  delta before local closeout

### Requirement: Optional Vendor SDKs Are Not Imported With Import Statements

A package module MUST NOT import, with an import statement outside a type-checking block, a
third-party distribution that a package of the repository declares as an extra, unless the module's
own package declares that distribution as a base dependency.

#### Scenario: an optional vendor SDK imported with an import statement fails

- GIVEN a package of the repository declares a third-party distribution as an extra
- WHEN a package module imports that distribution with an import statement outside a type-checking
  block, and the module's own package does not declare it as a base dependency
- THEN the repository's unit tests MUST fail and name the module, the line and the imported module

### Requirement: Modules Loaded By Name Belong To Declared Distributions

Every module that a package module loads by a literal name MUST belong to the standard library, to
the module's own package, or to a distribution that its own package declares as a base dependency or
in an extra.

#### Scenario: a module loaded by name from an undeclared distribution fails

- GIVEN a package module loads a module by a literal name
- WHEN that module belongs neither to the standard library, nor to the module's own package, nor to a
  distribution that its own package declares
- THEN the repository's unit tests MUST fail and name the module, the line and the loaded name

### Requirement: Optional Distributions Have Package Catalog Records

Every third-party distribution that a package declares as an extra MUST have a record in the package
catalog of `di-effect-core`, which maps it to its import path.

#### Scenario: an extra without a catalog record fails

- GIVEN a package declares a third-party distribution as an extra
- WHEN the package catalog holds no record for that distribution
- THEN the repository's unit tests MUST fail and name the distribution
