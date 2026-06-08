# repo-ontology-governance Specification

---

## Purpose

Tracked governance for repo-wide asset identity, canonical plane mapping, and ontology ownership.

---

## Requirements

### Requirement: Repo Asset Identity Is Typed And Path-Independent

The repository MUST assign canonical identity through typed asset IDs and declared asset kinds
rather than through raw filesystem paths alone.

#### Scenario: Asset identity survives path reorganization

- GIVEN a package, tool shell, proof set, document, or resource pack moves within its governed
  surface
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

#### Scenario: deprecated-term gate stays vocabulary-driven

- GIVEN active-scope governance needs retired terms, replacements, contextual exemptions, or scanned
  target surfaces
- WHEN the repository enforces terminology drift prevention
- THEN it MUST resolve that policy from `.config/tooling/repo/meta/vocabulary.toml`
- AND check-specific scripts MUST NOT hardcode a second divergent deprecated-term registry

#### Scenario: staged ontology retirement stays registry-driven

- GIVEN a retired ontology term still exists in bounded compatibility or migration shells
- WHEN the repository tracks its retirement
- THEN `.config/tooling/repo/meta/vocabulary.toml` MUST model whether that term is blocking or
  observe-only
- AND any target-path narrowing for that term MUST also live in the same registry instead of being
  hardcoded in a check script

#### Scenario: active-scope vocabulary targets resolve to current files

- GIVEN `.config/tooling/repo/meta/vocabulary.toml` declares active-scope target paths for retired
  term scanning
- WHEN the retired-term governance gate loads the tracked policy
- THEN every declared active-scope target path MUST resolve to an existing tracked file
- AND archived planning paths MUST NOT remain listed as active-scope target surfaces

#### Scenario: repo ontology live spec format drift is closed by the repository formatter

- GIVEN protected branch pre-push reports the repo ontology live spec as not formatted
- WHEN the drift is repaired
- THEN maintainers MUST run `di-effect docs format markdown` on that live spec file
- AND the repair MUST preserve repo ontology ownership semantics without introducing path-shaped
  compatibility aliases

### Requirement: Top-Level Surfaces Map To Stable Repo Planes

The repository MUST classify governed top-level surfaces as `Truth`, `Rule`, `Realization`, `Proof`,
or `State` before any derived package, workflow, or documentation grouping is applied.

#### Scenario: Canonical plane mapping stays single-valued

- GIVEN a maintainer classifies [`openspec/specs/`](../README.md),
  [`.config/tooling/repo/meta/README.md`](../../../.config/tooling/repo/meta/README.md),
  [`packages/`](../../../packages/), [`tests/`](../../../tests/), and `var/`
- WHEN the repo ontology is evaluated
- THEN those surfaces MUST resolve respectively to `Truth`, `Rule`, `Realization`, `Proof`, and
  `State`
- AND no governed surface MUST have more than one canonical plane assignment at the same time

#### Scenario: Derived groupings do not replace canonical planes

- GIVEN a portal, report, or generated architecture view groups multiple surfaces together
- WHEN maintainers inspect the resulting grouping
- THEN the grouping MUST remain a derived projection only
- AND the underlying canonical plane assignment MUST remain unchanged

### Requirement: Derived Projections Never Become Canonical Truth

The repository MUST treat catalogs, architecture renderings, indexes, manifests, and generated views
as derived projections that can be rebuilt from canonical sources.

#### Scenario: Generated view conflicts with canonical input

- GIVEN a generated catalog, architecture diagram, or manifest conflicts with canonical
  repo-ontology inputs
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
  package-owned command-plane sources, or [`tools/`](../../../tools/README.md)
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
owned path sets, and every same-assembly import target evaluated by strict publication proof MUST
resolve to exactly one module scope.

#### Scenario: Module contract row stays RepoOS-aligned

- GIVEN a canonical module dependency contract row
- WHEN repository policy loads that row
- THEN the row MUST declare a `mod:` source scope ID and `pkg:` owning assembly ID
- AND every allowed dependency target MUST resolve to another `mod:` ID inside that same assembly

#### Scenario: Module identity survives internal reorganization

- GIVEN maintainers move files between governed directories inside one assembly
- WHEN they keep the same module-scope identity and update owned paths
- THEN the repository MUST treat that as internal storage relocation instead of semantic replacement
- AND downstream proofs MUST continue to resolve the contract through the stable typed IDs

#### Scenario: MCP entrypoints consume repo helpers through declared module scopes

- GIVEN \[`mcp/servers/spec_native.py`\][implementation-mcp-server-spec-native] or
  \[`mcp/servers/runbook.py`\][implementation-mcp-server-runbook] need repo-root, PYTHONPATH, or
  local work-provider runtime probe helpers
- WHEN maintainers wire those helpers into MCP entrypoints
- THEN the entrypoints MUST consume them through declared MCP runtime adapter modules instead of
  undeclared direct imports from repo-support or work-tracking helpers
- AND \[`module_dependency_contracts.toml`\][config-module-dependency-contracts] MUST classify
  repo-owned inventory loaders such as `di_effect_tooling.repo.runbook_registry_inventory` under a
  declared typed module scope
- AND the module dependency contract check MUST pass without undefined same-assembly target scopes
  for those MCP surfaces

#### Scenario: strict push module scopes include concrete helper modules

- GIVEN a strict publication proof evaluates module dependency contracts
- WHEN a coordination surface imports a concrete task-branch helper module
- THEN that helper module MUST be owned by a declared typed module scope
- AND the source module scope MUST declare an allowed dependency edge to that target scope
- AND module dependency validation MUST pass without undefined same-assembly target scopes

#### Scenario: Execution capsule consumes readiness through a declared projection scope

- GIVEN a strict publication proof evaluates module dependency contracts
- WHEN the autonomy execution capsule imports transition readiness facts
- THEN the transition-pack catalog and readiness projection modules MUST be owned by a declared
  typed module scope
- AND the autonomy module scope MUST declare an allowed dependency edge to that projection scope
- AND module dependency validation MUST pass without undefined same-assembly target scopes

#### Scenario: strict publication proof sees newly extracted helper modules

- GIVEN a helper module is extracted inside an existing module ownership boundary
- WHEN strict publication proof evaluates same-assembly module imports that target the helper
- THEN `module_dependency_contracts.toml` MUST classify the helper path under the existing owner
  scope
- AND the repair MUST add only the concrete allowed dependency edge required by canonical helper
  imports when validation exposes a real dependency direction

### Requirement: Semantic Identifier Review Rejects Generic Compatibility Surfaces

The repository MUST not model non-`Python 3.12+` compatibility shims as semantic naming exceptions.
Semantic identifier review policy supports only `retain` and `rename_planned`; generic
compatibility-surface rows, sunset registries, migration notices, and deprecated-import allowlists
are forbidden.

#### Scenario: retired compatibility-surface section or decision survives

- GIVEN a semantic identifier review payload still contains the retired `compatibility_surface`
  table or a module row with `decision = "compatibility_surface"`
- WHEN repository policy loads that payload
- THEN policy loading MUST fail
- AND maintainers MUST delete the shim or migrate callers to the canonical module instead of
  preserving a second import authority

#### Scenario: retired shim metadata survives on a reviewed module row

- GIVEN a semantic identifier review module row still carries `canonical_import`, `owner`, `sunset`,
  `notice_path`, `change_slug`, or `allowed_deprecated_import_paths`
- WHEN repository policy loads that row
- THEN policy loading MUST fail
- AND the row MUST be rewritten as `retain` or `rename_planned`, or deleted entirely

### Requirement: Semantic Accuracy Closeout Reuses Canonical Gates

Repo-wide semantic accuracy work MUST close out through existing semantic naming, identifier review,
retired-term, Markdown reference-label, OpenSpec, and DocOS gates rather than introducing
phase-specific aliases, compatibility wrappers, or ad hoc review labels.

#### Scenario: SSOT remains the single source of truth principle

- GIVEN a live governed surface uses `SSOT`
- WHEN semantic accuracy review evaluates that usage
- THEN the usage MUST be retained only where it means single source of truth
- AND labels such as `SSOT-<suffix>` MUST be retained only when the suffix names an actual governed
  truth surface or approval class
- AND generic `SSOT-*` codes MUST be replaced with the concrete domain semantic name

#### Scenario: ordinal and broad labels are narrowed before closeout

- GIVEN a live governed label, reference key, module name, structured key, or document marker uses a
  positional or broad term such as `ref-N`, `final`, `current`, or `owner`
- WHEN the existing semantic governance gates classify the term as inaccurate for that context
- THEN maintainers MUST replace it with the concrete domain role or delete the retired surface
- AND maintainers MUST NOT preserve the old term through aliases, forwarding shells, or
  compatibility exceptions

#### Scenario: closeout semantic batch proof uses canonical gates

- GIVEN a repo-wide semantic accuracy batch reaches its closeout phase
- WHEN maintainers validate local closeout
- THEN full semantic naming, identifier-review, retired-term, and Markdown reference-label checks
  MUST run before merge
- AND OpenSpec archive layout, official validation, live-spec diff, artifact path, and change
  completeness gates MUST pass
- AND DocOS registry, artifact control, toctree, fast documentation checks, and diff hygiene MUST
  pass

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

### Requirement: RepoOS Checks Do Not Require Ignored Runtime State In Fresh CI

RepoOS generated projection checks MUST validate tracked generated projections without requiring
ignored runtime-state artifacts under `var/` to already exist in fresh CI checkouts.

#### Scenario: default runtime JSON is absent in clean CI

- GIVEN a fresh CI checkout does not contain `var/artifacts/repo/repo_ontology.json`
- WHEN `di-effect repo ontology generate --check` evaluates default RepoOS outputs
- THEN the check MUST NOT fail solely because the ignored runtime JSON is absent
- AND it MUST still validate the tracked generated markdown projection

#### Scenario: generation still writes runtime state

- GIVEN an operator runs `di-effect repo ontology generate`
- WHEN RepoOS projections are materialized
- THEN the command MUST continue writing `var/artifacts/repo/repo_ontology.json`
- AND it MUST continue writing the tracked generated markdown projection

### Requirement: Design-Prep Repo-Meta And Root-Layout Residue Stays Evidence-Only

Tracked design-prep resolution decisions MUST allow exact repo-meta and repo-root retained config
variants to close as rejected evidence when absorbing them would remove current executable ontology,
coverage, or root-layout contracts.

#### Scenario: retained repo-meta vocabulary rewrite is rejected

- GIVEN retained design-prep repo-meta files rename current control-plane terminology to registry or
  authority-surface wording
- AND current ADR, blueprint, live specs, and repo-meta docs still define the accepted control-plane
  authority model
- WHEN tracked exact-path resolutions classify those retained variants with decision `rejected`
- THEN terminal accounting MUST convert those paths to `closed_rejected`
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: retained surface-role contract deletion is rejected

- GIVEN a retained design-prep surface-role config removes current coverage taxonomy, coverage
  contracts, or current surface rows
- AND repo ontology tooling consumes those contracts as executable governance facts
- WHEN tracked exact-path resolutions classify the retained variant with decision `rejected`
- THEN the current coverage taxonomy and coverage contracts MUST remain authoritative
- AND default triage MUST exclude that path from open config-policy follow-up buckets

#### Scenario: retained repo-root target layout is rejected

- GIVEN a retained design-prep repo-root layout downgrades the current schema or removes
  parser-backed root groups, required README entries, local runtime exceptions, or host-state
  sections
- OR it pre-admits absent future roots or retired executable roots
- WHEN tracked exact-path resolutions classify the retained variant with decision `rejected`
- THEN the current root-layout parser-backed contract MUST remain authoritative
- AND future semantic-root migration MUST require a dedicated governed change

### Requirement: Repo Root Layout Requires Provider Project Surfaces

The repo-root layout contract MUST distinguish allowed root entries from provider-discovered project
surface files that are required for repository hosting and contributor navigation.

#### Scenario: required project surfaces fail closed when absent

- GIVEN `.config/tooling/repo/repo_root_layout.toml` declares required project surface files
- WHEN `di-effect repo check layout repo-root` evaluates git-visible root layout
- THEN missing required project surface files MUST be reported as repo-root layout issues
- AND the required project surface list MUST remain a subset of allowed root files

#### Scenario: root project surfaces stay in existing root groups

- GIVEN required project surface files are declared
- WHEN repo-root layout policy is parsed
- THEN those files MUST still be covered by the existing root group inventory
- AND the repository MUST NOT add a second project-surface registry for the same root-file set

### Requirement: GitLab Project Governance Surface Is Observed Explicitly

GitLab project-facing governance MUST distinguish tracked repository truth from provider observation
evidence. Remote project metadata, branch protection, license detection, and commit signature
verification MUST be classified as read-only evidence inputs so UI labels such as `Unverified` can
be traced to a concrete provider surface before maintainers change repository policy or content.

#### Scenario: GitLab project metadata observation names the failing surface

- GIVEN a retained GitLab project API payload is supplied to the GitLab governance checker
- WHEN the payload omits required project-surface discovery fields or reports disabled required
  project features
- THEN the checker MUST report the project metadata surface explicitly
- AND it MUST keep tracked root project files as repository truth rather than treating GitLab
  metadata as a second content authority

#### Scenario: GitLab branch protection observation separates developer push from maintainer closeout

- GIVEN retained GitLab protected-branch payloads are supplied to the GitLab governance checker
- WHEN `dev` or `master` branch protection allows ordinary developer direct push or force push
- THEN the checker MUST report branch-protection drift
- AND maintainer-only direct push MAY remain valid when the tracked policy declares it as closeout
  or break-glass publication authority

#### Scenario: GitLab commit signature observation is distinct from project metadata

- GIVEN a retained GitLab commit-signature payload is supplied to the GitLab governance checker
- WHEN the payload reports a non-verified status or unsupported signature type
- THEN the checker MUST report commit-signature drift explicitly
- AND the checker MUST NOT classify that failure as license, wiki, README, or CI/CD project-surface
  drift

#### Scenario: GitLab license detection observation is distinct from commit verification

- GIVEN a retained GitLab project API payload with license detection fields is supplied to the
  GitLab governance checker
- WHEN the license key or license URL does not match the tracked project-surface policy
- THEN the checker MUST report license-detection drift explicitly
- AND the checker MUST NOT classify that failure as commit-signature verification drift

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories, and the
topology contract MUST be enforced by executable changed-scope proof.

#### Scenario: examples root has semantic public topology

- GIVEN a maintainer inspects the tracked `examples/` tree
- WHEN examples are organized by subject
- THEN core contract examples MUST live under `examples/core/`
- AND pipeline DSL examples MUST live under `examples/pipeline_dsl/`
- AND data-platform examples MUST live under `examples/data_platform/`
- AND notebooks MUST live under the capability root they teach
- AND tracked notebooks MUST be cataloged as interactive references that stay outside workflow proof
  sweeps
- AND every cataloged notebook MUST declare a cataloged public Python example as its executable
  reference authority
- AND the executable reference authority MUST share the notebook subject and semantic leaf
- AND data-platform hot-path blueprints MUST remain under `examples/data_platform/`
- AND `examples/__init__.py` MUST remain declaration-only so tooling resolves repo-owned examples as
  a first-party package root before any external `examples` package

#### Scenario: examples root rejects second owner layers

- GIVEN tracked files are added or moved under `examples/`
- WHEN their paths are reviewed
- THEN top-level roots such as `learning/`, `solutions/`, `fixtures/`, or `production/` MUST NOT be
  introduced as owner surfaces
- AND support helpers MUST remain private to `examples/_runtime/` or the owning capability root
- AND data-platform support helpers MUST live under `examples/data_platform/_runtime/`

#### Scenario: examples root rejects runtime state

- GIVEN tracked files are added or moved under `examples/`
- WHEN their paths are reviewed
- THEN no tracked path MUST live under `examples/var/`
- AND generated runtime output MUST remain under root `var/`
- AND format-selection policy MUST NOT allowlist generated artifact prefixes beneath `examples/`

#### Scenario: examples navigation resolves public entrypoints through semantic leaves

- GIVEN a maintainer opens the tracked examples navigation surfaces
- WHEN `examples/index.md` lists lookup entries for public examples
- THEN the index MUST group entries by the semantic top-level examples subjects
- AND data-platform entries MUST resolve through the canonical `examples/data_platform/` leaves
- AND the index MUST contain a tested catalog projection block derived from the structured examples
  catalog
- AND the index MUST contain a tested notebook projection block derived from `NOTEBOOK_CATALOG`
- AND the notebook projection block MUST show each notebook's executable reference authority
- AND cataloged notebook paths MUST NOT be repeated in handwritten index tables outside the notebook
  projection block
- AND the index MUST NOT promote private `_...` helper paths as standalone example families
- AND the index MUST NOT represent generated runtime output under `examples/` as authored example
  truth

#### Scenario: examples content exposes current proof boundaries without changing owners

- GIVEN a maintainer opens `examples/README.md`, `examples/index.md`, or `examples/reference.md`
- WHEN those surfaces describe current examples support
- THEN they MUST preserve the semantic top-level subjects `core`, `pipeline_dsl`, and
  `data_platform`
- AND they MUST point runtime output to repository root `var/` rather than `examples/var/`
- AND they MUST describe private `_...` helper paths as implementation support rather than
  standalone example families
- AND they MUST route current support lookup through repo-owned commands and proof boundaries rather
  than through solution, production, fixture, or learning-stage owner layers
- AND public example code names and test stories MUST follow the same semantic subject boundaries
  rather than retaining obsolete posture or lifecycle labels

#### Scenario: examples workflow inventory owns executable proof selection

- GIVEN a maintainer changes public Python examples or example workflow sweep selection
- WHEN `di-effect repo workflow examples` or `di-effect repo workflow data-platform examples`
  resolves executable examples
- THEN the workflow selection MUST come from one package-owned examples catalog
- AND that catalog MUST store each public Python example as one structured record with path,
  top-level subject, semantic leaf, proof kind, workflow-lane flags, e2e opt-in status, and support
  boundary
- AND `examples/index.md` MUST remain the human lookup projection over cataloged public Python
  entrypoints
- AND the index projection MUST include every cataloged public Python entrypoint
- AND default sweep entries, data-platform workflow entries, spec-source entries, and opt-in e2e
  entries MUST remain distinguishable in that catalog
- AND cataloged public Python paths MUST be classified as payload runners, exit-code runners, or
  spec sources through that structured record rather than through parallel hand-maintained
  inventories

#### Scenario: public examples use current subject and proof wording

- GIVEN a maintainer edits public Python examples, interactive notebooks, or private support code
  that emits public example output
- WHEN example source, module docstrings, notebook text, console section titles, or test stories
  describe the example
- THEN they MUST use current semantic subject names and proof boundaries
- AND cataloged public Python examples MUST declare responsibility, usage, and boundary in the
  module docstring
- AND public examples with a `main()` entrypoint MUST return a deterministic payload or explicit
  process exit code
- AND tracked notebooks MUST remain output-free interactive references with current runtime-boundary
  wording
- AND tests that inspect notebook JSON files MUST use the repository JSON boundary helpers rather
  than direct text reads and ad hoc JSON parsing
- AND interactive notebooks MUST use the same canonical public imports as the Python examples for
  the subject they teach
- AND interactive notebooks MUST NOT inspect private implementation state to prove public behavior
- AND notebook source checks MUST reject stale local install hints in cataloged notebooks
- AND the first dependency injection notebook MUST preserve missing-registration,
  annotation-mismatch, and circular-dependency troubleshooting order
- AND they MUST NOT retain obsolete architecture, contract-layer, solution-layer, learning-stage,
  production-posture, platform-posture, proof-of-concept, fluent-API, or target-backend labels as
  public example identity

#### Scenario: examples topology proof rejects drift before workflow execution

- GIVEN a maintainer changes tracked files under `examples/`
- WHEN changed-scope proof inspects the examples tree
- THEN only the semantic roots `core/`, `pipeline_dsl/`, `data_platform/`, and `_runtime/` plus
  root-level narrative files MAY exist directly under `examples/`
- AND forbidden roots including `solutions/`, `learning/`, `fixtures/`, `production/`, `_support/`,
  and `var/` MUST fail executable proof
- AND each cataloged Python example path MUST exist under the declared subject root
- AND each cataloged data-platform Python example path MUST resolve through the declared
  data-platform semantic leaf

#### Scenario: public examples derive console output scope from module identity

- GIVEN a cataloged public Python example emits console output through the examples runtime helper
- WHEN changed-scope proof inspects the example source
- THEN the public example MUST use the module-derived `example_module_output(__name__)` helper
- AND the public example MUST NOT call `example_output(...)` with a hand-written output scope
- AND payload summary entrypoints MAY continue using payload-summary helpers at `__main__`
  boundaries

#### Scenario: cataloged notebooks stay aligned with executable authorities

- GIVEN a maintainer edits a cataloged interactive notebook under `examples/`
- WHEN the notebook is validated by examples catalog governance
- THEN the notebook MUST reference its cataloged executable authority example
- AND notebook source MUST use the canonical public imports and runner idioms for that authority
- AND notebook source MUST NOT retain retired runtime-context imports, noncanonical pipeline step
  imports, stale install troubleshooting, or obsolete sequence-completion labels
- AND the notebook MUST remain output-free and execution-count-free

#### Scenario: cataloged notebook code cells stay static Python

- GIVEN a maintainer edits a cataloged interactive notebook under `examples/`
- WHEN examples catalog governance inspects notebook code cells
- THEN each code cell MUST parse as Python source without executing the notebook
- AND notebook code cells MUST NOT use frontend-only magic or shell command prefixes
- AND the proof MUST use the repository JSON loading boundary for notebook documents

#### Scenario: examples docs keep catalog facts in owner projections

- GIVEN a maintainer edits `examples/README.md`, `examples/index.md`, or
  `examples/catalog-governance.md`
- WHEN examples documentation is validated
- THEN exact public example path inventories MUST appear only through generated catalog projections
  or executable catalog owner code
- AND `examples/README.md` MUST remain a top-level boundary and proof-summary surface rather than a
  public entrypoint inventory
- AND `examples/index.md` MUST remain the generated lookup surface rather than a parallel
  handwritten catalog
- AND `examples/catalog-governance.md` MUST describe durable maintenance rules rather than one-pass
  progress phases

#### Scenario: examples closure proof covers catalog workflows and cleanup

- GIVEN a maintainer closes a multi-phase examples topology or documentation refactor
- WHEN the examples subject is judged complete
- THEN closure proof MUST include examples catalog tests, docs projection checks, examples workflow
  gates, data-platform workflow gates, OpenSpec archive/live-spec validation, and whitespace checks
- AND local examples task worktrees created for the batch MUST be closed or explicitly outside the
  completed examples scope
- AND post-closeout proof SHOULD be repeated from the primary checkout after local task closeout

### Requirement: Data-Platform Example Support Packages Stay Private

The repository examples tree MUST keep data-platform leaf support packages private unless they are
cataloged public entrypoint groups or approved fixture roots.

#### Scenario: data-platform support packages stay private inside semantic leaves

- GIVEN a maintainer changes tracked Python files under `examples/data_platform/<leaf>/`
- WHEN a directory below the leaf is not a public catalog entrypoint group and not an approved
  fixture root
- THEN the support directory MUST use a private underscore-prefixed package name
- AND public data-platform lookup MUST continue resolving through cataloged entrypoint modules
- AND feature-store support code MUST NOT use non-private `model`, `runtime`, or `workflow` package
  names as public topology

### Requirement: Examples Documentation Proof Matrix Is Catalog-Derived

The repository examples documentation MUST expose tested proof coverage derived from the structured
examples catalog rather than maintaining separate proof inventories by hand.

#### Scenario: examples README proof matrix matches the catalog

- GIVEN `examples/README.md` describes subject and proof coverage
- WHEN changed-scope proof inspects the README
- THEN the README MUST contain a `DOC-AUTO` proof matrix block rendered from `EXAMPLE_CATALOG`
- AND that block MUST group cataloged public examples by subject and semantic leaf
- AND that block MUST include public entry counts, proof kinds, and workflow lanes
- AND integration tests MUST compare the README block to the renderer output

### Requirement: Retired-Term Active Targets Follow Current Files

Retired-term active-scope policy targets MUST follow current tracked authority files when planning
surfaces move.

#### Scenario: moved planning cutover target uses archived planning index

- GIVEN the planning cutover index has moved out of `docs/planning/cutover/README.md`
- WHEN `.config/tooling/repo/meta/vocabulary.toml` declares retired-term active-scope target paths
- THEN the policy MUST point at the current tracked planning archive index
- AND maintainers MUST NOT recreate the removed planning cutover README as a compatibility target

### Requirement: Workflow Execution Helpers Stay Scope-Classified

Workflow execution helper modules consumed by docs automation MUST be classified under a typed
module dependency scope.

#### Scenario: docs automation consumes examples projection helper through declared scope

- GIVEN docs auto-block rendering imports `di_effect_tooling.workflow.execution.example_docs`
- WHEN strict publication proof evaluates same-assembly module imports
- THEN `workflow/execution/example_docs.py` MUST be owned by
  `mod:di-effect-tooling.workflow.execution`
- AND docs automation MUST rely on the existing docs-to-workflow execution dependency edge instead
  of adding duplicate projection ownership

### Requirement: Repo Ontology Specifications Stay Formatter-Stable

Repo ontology governance specifications MUST remain in repository Markdown formatter output form so
full closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes repo ontology spec structure

- GIVEN a live `repo-ontology-governance` OpenSpec specification participates in full closure
  profile validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected repo ontology specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `repo-ontology-governance`
  OpenSpec delta before local closeout

### Requirement: Generated Documentation Projections Have Typed Derived Identity

Generated documentation projection files MUST be classified as derived documentation assets with a
distinct storage boundary, while their source records remain the canonical owners of the facts they
project.

#### Scenario: generated docs use generated projection classification

- GIVEN DocOS registry or taxonomy classifies a tracked path under `docs/_generated/`
- WHEN repo ontology or docs catalog generation evaluates that path
- THEN the path MUST resolve to a generated documentation projection classification
- AND `source_of_truth` MUST remain false
- AND `authority` MUST remain derived
- AND the row MUST preserve enough owner or provenance metadata for humans and agents to find the
  canonical source

#### Scenario: derived projection conflicts with owner source

- GIVEN a generated documentation projection conflicts with a source decision record, registry row,
  OpenSpec spec, or repo ontology input
- WHEN maintainers evaluate the conflict
- THEN the owner source MUST remain authoritative
- AND the projection MUST be regenerated or corrected through the generator path
