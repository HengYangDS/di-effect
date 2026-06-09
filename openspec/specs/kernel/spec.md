# kernel Specification

---

## Purpose

Establish a package-first core where the `di-effect-core` and `di-effect-tooling` packages provide
the authoritative bootstrap and execution environment, while the bare-repo bootstrap plane stays
thin and bootstrap-safe.

---

## Requirements

### Requirement: Governance Package Core

The core runtime MUST enforce mandatory IR emission and audit envelope wrapping for all
subject-transition events.

#### Scenario: Mandatory Audit Wrap

- Given a core runtime transition
- When the execution begins
- Then the transition MUST emit a signed Audit Envelope containing the transition's IR CAS hash.

### Requirement: Unified CLI Entry Point

The repository MUST implement `di-effect-cli` as the unified entry point.

#### Scenario: env doctor uses the unified CLI entry point

When checking environment readiness, the developer must use
`di-effect env doctor --repo-root <repo-root>`.

### Requirement: Universal Gate Hardening

The Universal Gate MUST be elevated to strict-blocking mode.

#### Scenario: architecture contract violations block commits

When a commit is made that violates architecture contracts, the pre-commit hook must block the
operation.

### Requirement: Public Env Plane Stays Thin

The `di-effect env ...` public env plane MUST stay thin over canonical package owners.

#### Scenario: env bootstrap delegates to package owners

When environment bootstrap is required from a bare repo root, the public env plane must delegate to
package-owned control or management modules instead of owning standalone logic.

### Requirement: Kernel CLI Runtime Defers Framework Imports Outside CLI Paths

The repository kernel MUST defer `click`, `typer`, and `cyclopts` imports until CLI-only code paths
actually use those frameworks. Non-CLI runtime helpers exported from
`di_effect_tooling.cli.runtime.entrypoint` MUST remain importable without eagerly loading parser
frameworks.

#### Scenario: non-CLI helper import avoids eager framework loading

- GIVEN a repo-local validation or metadata helper imports `CLIError` or other non-CLI helpers from
  `di_effect_tooling.cli.runtime.entrypoint`
- WHEN that helper module is imported in a minimal environment
- THEN `click` and `typer` MUST not be imported eagerly
- AND the non-CLI helper import MUST remain available without CLI framework side effects

#### Scenario: CLI entrypoints still resolve framework APIs on first use

- GIVEN a CLI script imports `click` or `typer` from `di_effect_tooling.cli.runtime.entrypoint`
- WHEN the script constructs CLI commands or handles click-specific runtime exceptions
- THEN the runtime surface MUST resolve the real framework modules on first use
- AND existing CLI behavior MUST stay intact

#### Scenario: cyclopts pilot leaf command bindings are declared and behavior-proved

- GIVEN a public command-plane leaf command is migrated to the Cyclopts pilot binding
- WHEN the command registry declares the command as `cyclopts_app`
- THEN the command tool id MUST also be listed in the tracked CLI framework pilot authority
- AND the CLI framework check MUST reject undeclared `cyclopts_app` command-plane bindings
- AND focused tests MUST invoke the migrated command through its Cyclopts `main(...)` entrypoint
- AND the command runtime API MUST remain callable without requiring root command-plane composition

#### Scenario: cyclopts pilot semantic-family leaf bindings preserve parity

- GIVEN a bounded semantic family of public command-plane leaf commands is migrated to the Cyclopts
  pilot binding
- WHEN each command registry entry declares the command as `cyclopts_app`
- THEN every migrated command tool id MUST also be listed in the tracked CLI framework pilot
  authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke every migrated command through its Cyclopts `main(...)` entrypoint
- AND each command's runtime check behavior MUST remain callable without requiring root
  command-plane composition

#### Scenario: cyclopts pilot governance-policy leaf bindings preserve parity

- GIVEN governance-policy public command-plane leaf commands are migrated to the Cyclopts pilot
  binding
- WHEN each command registry entry declares the command as `cyclopts_app`
- THEN every migrated command tool id MUST also be listed in the tracked CLI framework pilot
  authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke every migrated command through its Cyclopts `main(...)` entrypoint
- AND each command's runtime check behavior MUST remain callable without requiring root
  command-plane composition

#### Scenario: cyclopts pilot callback metadata consumers follow active callbacks

- GIVEN a public command-plane leaf command is migrated to the Cyclopts pilot binding
- AND governance code needs to inspect callback option defaults for policy coverage
- WHEN the migrated module exposes a Cyclopts callback and a separate runtime API
- THEN metadata consumers MUST inspect the active CLI callback defaults rather than the runtime API
- AND missing callback parameters MUST become policy issues rather than unhandled reflection errors

#### Scenario: cyclopts pilot exception-budget governance leaf preserves parity

- GIVEN the exception-budget public command-plane leaf command is migrated to the Cyclopts pilot
  binding
- WHEN the command registry entry declares the command as `cyclopts_app`
- THEN the migrated command tool id MUST also be listed in the tracked CLI framework pilot authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke the migrated command through its Cyclopts `main(...)` entrypoint
- AND exception-budget runtime check behavior MUST remain callable without requiring root
  command-plane composition

#### Scenario: cyclopts pilot worktree safety leaf bindings preserve parity

- GIVEN worktree safety public command-plane leaf commands are migrated to the Cyclopts pilot
  binding
- WHEN each command registry entry declares the command as `cyclopts_app`
- THEN every migrated command tool id MUST also be listed in the tracked CLI framework pilot
  authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke every migrated command through its Cyclopts `main(...)` entrypoint
- AND primary-branch, primary-mutation, and single-writer runtime behavior MUST remain callable
  without requiring root command-plane composition

#### Scenario: cyclopts pilot quality BOM leaf binding preserves parity

- GIVEN the public `repo.check.quality.bom` leaf command is migrated to the Cyclopts pilot binding
- WHEN the command registry entry declares the command as `cyclopts_app`
- THEN the migrated command tool id MUST also be listed in the tracked CLI framework pilot authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke the migrated command through its Cyclopts `main(...)` entrypoint
- AND positional scan paths and `--targets-file` scoped-target expansion MUST remain available
- AND BOM/line-ending runtime behavior MUST remain callable without requiring root command-plane
  composition

#### Scenario: cyclopts pilot quality diff-coverage leaf binding preserves parity

- GIVEN the public `repo.check.quality.diff-coverage` leaf command is migrated to the Cyclopts pilot
  binding
- WHEN the command registry entry declares the command as `cyclopts_app`
- THEN the migrated command tool id MUST also be listed in the tracked CLI framework pilot authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke the migrated command through its Cyclopts `main(...)` entrypoint
- AND coverage JSON, base/head refs, threshold, and missing-line display options MUST remain
  available
- AND diff-coverage runtime behavior MUST remain callable without requiring root command-plane
  composition

#### Scenario: cyclopts pilot portability-imports leaf binding preserves parity

- GIVEN the public `repo.check.portability.imports` leaf command is migrated to the Cyclopts pilot
  binding
- WHEN the command registry entry declares the command as `cyclopts_app`
- THEN the migrated command tool id MUST also be listed in the tracked CLI framework pilot authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke the migrated command through its Cyclopts `main(...)` entrypoint
- AND positional scan paths and `--targets-file` scoped-target expansion MUST remain available
- AND portability-import runtime behavior MUST remain callable without requiring root command-plane
  composition

#### Scenario: cyclopts pilot module-layout leaf binding preserves parity

- GIVEN the public `repo.check.layout.module-layout` leaf command is migrated to the Cyclopts pilot
  binding
- WHEN the command registry entry declares the command as `cyclopts_app`
- THEN the migrated command tool id MUST also be listed in the tracked CLI framework pilot authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke the migrated command through its Cyclopts `main(...)` entrypoint
- AND positional scan paths, changed-scope refs, and cache controls MUST remain available
- AND module-layout runtime behavior MUST remain callable without requiring root command-plane
  composition

#### Scenario: cyclopts pilot module-layout normalizer leaf binding preserves parity

- GIVEN the public `repo.normalize.module-layout` leaf command is migrated to the Cyclopts pilot
  binding
- WHEN the command registry entry declares the command as `cyclopts_app`
- THEN the migrated command tool id MUST also be listed in the tracked CLI framework pilot authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke the migrated command through its Cyclopts `main(...)` entrypoint
- AND positional normalization paths, changed-scope refs, apply mode, all-files mode, rebuild mode,
  and full-apply drift controls MUST remain available
- AND module-layout normalization runtime behavior MUST remain callable without requiring root
  command-plane composition

#### Scenario: cyclopts pilot CLI proof leaf bindings preserve parity

- GIVEN the public CLI proof leaves `repo.check.cli.help-contract`, `repo.check.cli.smoke`, and
  `repo.check.cli.completions` are migrated to Cyclopts pilot bindings
- WHEN each command registry entry declares the command as `cyclopts_app`
- THEN every migrated command tool id MUST also be listed in the tracked CLI framework pilot
  authority
- AND the CLI framework check MUST reject undeclared or stale Cyclopts pilot command declarations
- AND focused tests MUST invoke every migrated command through its Cyclopts `main(...)` entrypoint
- AND help lock writing, help lock checking, smoke path scoping, smoke version/cache controls,
  completion path scoping, completion shell selection, and completion cache controls MUST remain
  available
- AND CLI proof runtime behavior MUST remain callable without requiring root command-plane
  composition

### Requirement: Host Env Contract And Manager Are Self-Hosting

The repository kernel MUST keep the canonical host-env contract loader and manager runnable from a
bare interpreter using only the Python standard library and bootstrap-safe package owners in the
checked-out repository tree.

#### Scenario: bare interpreter can doctor the tracked host env without bootstrap drift

- GIVEN `di_effect_tooling.cli`, `click`, `typer`, `di_effect_stdlib`, and `lazy_object_proxy`
  imports are unavailable in the active interpreter
- WHEN an operator runs `di-effect env doctor --repo-root <repo-root>`
- THEN the command MUST still load the tracked host-env contract and emit a deterministic status
  report
- AND the command MUST fail only on real contract/manager state, not because the shared CLI runtime
  was imported first

#### Scenario: bootstrap shell delegates to the canonical package owner

- GIVEN `di_effect_tooling.repo.host_env.management` is the canonical host-env behavior owner
- WHEN an operator runs `di-effect env apply`, `doctor`, or `python`
- THEN the bootstrap shell MUST delegate host-env behavior to the package owner instead of
  reimplementing the logic locally
- AND host-env status formatting MUST come from the same canonical owner

#### Scenario: bootstrap kernels reject shared config no-op controls

- GIVEN the internal bootstrap-safe host-env and requirements control kernels sit behind the public
  `di-effect env` command plane
- WHEN an operator calls those internal kernels directly with `--config`, `--config-section`, or
  `--log-json`
- THEN argparse MUST reject the unsupported option instead of accepting it as a compatibility no-op
- AND command-plane config controls MUST remain owned by the public Cyclopts command surfaces that
  actually apply shared config and logging behavior

#### Scenario: lightweight interpreter ensure does not replay full dependency sync

- GIVEN an operator runs `di-effect env python --ensure`
- WHEN the canonical host env already exists or only the interpreter minor version needs repair
- THEN the command MUST ensure interpreter availability and print the canonical Python path
- AND it MUST NOT replay locked requirements installation on every call
- AND full dependency convergence MUST remain explicit through `di-effect env apply`

#### Scenario: doctor validates explicit lock-sync proof instead of manifest preload

- GIVEN `pixi.toml` plus `pixi.lock` define the canonical host-env substrate
- AND locked requirements sync has not been proven for the current lock/interpreter pair
- WHEN an operator runs `di-effect env doctor`
- THEN the command MUST fail host-env readiness
- AND it MUST point at `env apply` as the repair surface
- AND it MUST report the shared proof artifact path used for cross-worktree readiness validation

#### Scenario: public setup surfaces no longer advertise repo-local dev env bootstrap flows

- GIVEN the tracked host env is the canonical local development baseline
- WHEN an operator follows the public onboarding, runbook, README, or justfile environment entry
  surfaces
- THEN those surfaces MUST point to `di-effect env` and `di-effect env install`
- AND they MUST NOT present repo-local `uv` / `pip + venv` / Poetry development setup as the primary
  path

### Requirement: Install Requirements Entrypoint Is Self-Hosting

The repository kernel MUST keep `di-effect env install` runnable from a bare interpreter without
bootstrap drift or premature CLI-runtime imports.

#### Scenario: clean interpreter resolves the canonical requirements path

- GIVEN `di_effect_tooling.cli`, `click`, and `typer` imports are unavailable in the active
  interpreter
- WHEN an operator runs `di-effect env install --group dev --print-path`
- THEN the command MUST resolve the canonical requirements file path and exit successfully
- AND the bootstrap shell MUST keep delegating requirements resolution to the canonical
  package-owned requirements-management logic

#### Scenario: install command preserves lock-first behavior

- GIVEN an operator runs `di-effect env install --group dev --require-lock`
- WHEN the matching lockfile exists
- THEN the command MUST install from the lockfile instead of silently floating to a `.txt`
  requirements manifest

### Requirement: Kernel Policy Concepts Keep One Canonical Naming Surface

The repository kernel MUST not keep transitional policy alias modules or alias check entrypoints
once the canonical policy surface exists and no tracked in-tree behavior depends on the alias.

#### Scenario: canonical policy modules replace alias naming shells (Fold: di-effect-core (runtime.invocation))

- GIVEN `di-effect-core (runtime.invocation)` was a transitional naming shell for shared invocation
  context.
- WHEN `InvocationContext` and scope binding are moved to `di_effect_core.runtime.invocation`.
- THEN `di-effect-core (runtime.invocation)` MUST be removed from the active package set.
- AND all internal consumers MUST import from `di_effect_core.runtime.invocation`.
- AND the legacy `di_effect_surface` namespace MUST NOT remain as a compatibility alias.

### Requirement: Subject Routing Truth Source Consolidation

The repository MUST maintain exactly one canonical subject-routing and waiver registry in
`system/routing.toml`. Historical planning (`profile.toml`) or standalone exception
(`exceptions.toml`) registries MUST be decommissioned.

#### Scenario: subject-routing readers resolve waivers from the canonical registry

- GIVEN a governed subject has declared `waiver` entries in `system/routing.toml`
- AND the retired `system/exceptions.toml` file has been moved to archive
- WHEN canonical subject-routing or exception-policy readers load waiver data
- THEN the returned payload MUST include the dynamic projection of those waivers
- AND it MUST remain consumable by exception-policy readers without parallel truth sources
- AND maintainers MUST NOT restore standalone governance-kernel bootstrap helpers or exception
  registries as parallel truth sources

### Requirement: Stale Agent Detection

The control plane MUST identify and warn about agents whose heartbeats are older than 120 seconds.

#### Scenario: Stale Warning on Board

- Given a stale pulse file (>120s old)
- When the board is synchronized
- Then the agent status MUST be displayed as 'stale' with its age.

### Requirement: Durable Transition Execution Has One Canonical Runtime Owner

The repository kernel MUST separate durable transition execution shells from external orchestrator
adapter surfaces and MUST keep exactly one canonical repo-runtime durable executor at a time.

#### Scenario: Temporal remains the repo-kernel durable executor

- GIVEN repo-owned unattended execution runs through the governed local runtime stack
- WHEN maintainers classify the workflow technologies involved
- THEN Temporal MUST be treated as the durable transition executor for repo-system transitions
- AND Airflow, Dagster, Prefect, and DolphinScheduler MUST NOT become co-equal kernel runtime owners
  solely because the repository can export capability workflows to them

#### Scenario: future Argo adoption is judged as a worker-shell replacement question

- GIVEN maintainers evaluate Argo Workflows for future durable execution
- WHEN they compare it with the current Temporal runtime
- THEN Argo MUST be treated as a candidate worker or execution shell for the same durable-transition
  subject
- AND the repository MUST NOT introduce Argo beside Temporal as a second co-equal durable executor
  for the same kernel runtime

### Requirement: Kernel-Governed Surfaces Converge On Canonical Owners

The repository kernel MUST keep governed package, script, and test surfaces on concrete
package-owned owners instead of forwarding residue, script-local default coupling, or direct fixture
writes that bypass canonical helpers.

#### Scenario: boundary-only package root does not re-export implementation

- GIVEN a package or subpackage root exists only to mark a governed kernel boundary
- WHEN maintainers audit its `__init__.py`
- THEN the file MUST stay boundary-only
- AND it MUST NOT import or re-export sibling implementation symbols as active repository truth

#### Scenario: governed automation scripts share defaults through package owners

- GIVEN a governed automation script needs profile-backed defaults or a report-path contract that
  another workflow also consumes
- WHEN the script resolves those defaults
- THEN it MUST load tracked action-profile data from the script surface required by policy
- AND any reusable compatibility or cross-workflow default logic MUST live in a package-owned helper
  instead of a sibling script import
- AND canonical artifact families MUST continue to resolve through the shared artifact modules

#### Scenario: governed tests write TOML fixtures through canonical helpers

- GIVEN a governed test needs to materialize a TOML fixture that will be inspected by policy or
  runtime loaders
- WHEN the fixture is written to disk
- THEN the test MUST use the canonical TOML test helper surface
- AND direct TOML `Path.write_text(...)` fixture writes MUST be treated as kernel residue

### Requirement: Kernel Defines One Dual-Rail Governance And Capability Fabric

The repository kernel MUST define current-epoch architecture as one DI+Effect fabric with a
system/governance rail and a capability rail sharing the same lower contract, IR, Effect,
runtime-plan, evidence, and Chronicle substrate.

#### Scenario: governance and capability rails share the same execution grammar

- GIVEN a system/governance transition or a capability transition is authored
- WHEN the transition is prepared for execution or projection
- THEN it MUST be explainable through the shared chain:
  `subject or capability spec -> contract -> IR -> Effect or Computation -> runtime plan or compiled
  source -> adapter or worker -> outcome -> evidence -> Chronicle -> evolve`
- AND the rail distinction MUST describe subject ownership, not a separate semantic kernel

#### Scenario: design decisions cite documentation and code evidence

- GIVEN a design decision changes kernel, governance, capability, runtime, proof, or current-vs-
  target semantics
- WHEN the decision is recorded
- THEN it MUST cite at least one tracked documentation authority
- AND it MUST cite at least one current code or configuration authority
- AND decisions without both forms of evidence MUST remain proposals, not current implementation
  claims

#### Scenario: mutation promotion readiness fails closed before runtime support

- GIVEN a transition preflight is asked whether mutation promotion is ready
- WHEN coordination safety, peer worktree cleanliness, rollback evidence, proof availability,
  evidence sink availability, allowed target scope, or provider membrane mutation support is missing
- THEN the preflight MUST report a blocked mutation readiness gate
- AND it MUST identify the missing gate facts without executing mutation, rollback, provider
  execution, provider persistence, or target-backend execution

#### Scenario: mutation promotion readiness can be proven by explicit gate evidence

- GIVEN a transition preflight receives explicit safe coordination, clean peers, rollback evidence,
  proof refs, evidence sink refs, allowed target scope, and a provider membrane that supports
  execution, persistence, mutation, and rollback
- WHEN the preflight evaluates mutation readiness
- THEN the preflight MUST report the gate as ready
- AND it MUST still report that no mutation was executed by the preflight itself

#### Scenario: mutation preflight emits compact gate summary refs

- GIVEN a transition preflight evaluates mutation promotion readiness
- WHEN it emits a readiness payload
- THEN the payload MUST include a compact gate summary with gate counts, ready gate ids, blocked
  gate ids, evidence refs, blocker refs, and promotion status
- AND the summary MUST remain a read-only audit projection that does not execute mutation, rollback,
  provider execution, provider persistence, or target-backend execution

#### Scenario: mutation preflight emits a promotion contract

- GIVEN a transition preflight evaluates mutation promotion readiness
- WHEN it emits a readiness payload
- THEN the payload MUST include a fail-closed promotion contract with required gate ids, ready gate
  ids, blocked gate ids, evidence refs, blocker refs, and promotion status
- AND the contract MUST state that current-LTS mutation execution is not enabled by the preflight
  itself
- AND the contract MUST remain read-only and MUST NOT execute mutation, rollback, provider
  execution, or provider persistence

#### Scenario: mutation pilot remains synthetic until runtime gates close

- GIVEN all mutation readiness gates are supplied as explicit evidence
- WHEN the preflight reports promotion readiness
- THEN it MAY report synthetic preflight readiness
- BUT it MUST keep the pilot mode scoped to synthetic preflight only
- AND it MUST report that no mutation was executed

### Requirement: Transition Runs Use Controlled Effect Levels

The shared transition runtime MUST expose effect levels as an explicit pack contract and MUST fail
closed before proof, provider, evidence, Chronicle, projection, or mutation side effects when the
selected pack does not support the requested effect level.

#### Scenario: apply is blocked without an execution closure

- GIVEN a transition profile resolves to a current governance or capability pack
- AND the pack declares only `dry-run` and `advise` effect levels
- WHEN `di-effect repo transition run --profile profile.json --effect-level apply` is evaluated
- THEN the controlled run MUST return a blocked transaction envelope
- AND it MUST report that `apply` is unsupported for the selected pack
- AND it MUST NOT execute proofs, providers, evidence writes, Chronicle writes, projections, or
  mutations

#### Scenario: projection-only dry-run and advise stay side-effect-free

- GIVEN a transition profile resolves to a current governance or capability pack
- WHEN the profile is run with `dry-run` or projection-only `advise` effect level
- THEN the run MUST emit a succeeded controlled transaction envelope
- AND it MUST keep all runtime side-effect flags false

#### Scenario: explicit local filesystem advise runs bounded adapters

- GIVEN a transition profile resolves to a current governance or capability pack that supports
  `advise`
- WHEN
  `di-effect repo transition run --profile profile.json --effect-level advise --filesystem-runtime`
  is invoked
- THEN the runtime MUST execute only the explicit local filesystem adapter closure
- AND it MUST write bounded state snapshot and advice JSON refs before evidence publication
- AND it MAY execute declared local proof commands as bounded local proof evidence
- AND it MUST write local evidence, Chronicle-ready event, and projection JSON
- AND it MUST publish compact workcell and capsule refs beside the local evidence sink
- AND it MUST report provider execution, provider persistence, mutation, rollback, block, and auto
  behavior as not executed or unsupported

### Requirement: Governance Runtime Closes Planning To Evidence Through Injected Capabilities

The governance rail MUST evolve from planning-only Effects into an explicit transition runtime that
composes subject resolution, planning, mutation, proof execution, Chronicle persistence, and
projection publishing through injected capabilities.

#### Scenario: planning-only governance is not reported as complete runtime support

- GIVEN `plan_governance_transition()` can build a `GovernancePlan`
- WHEN docs, CLI output, or design artifacts describe governance support
- THEN they MUST NOT claim full governance runtime support until mutation, proof execution,
  Chronicle persistence, and projection publishing have one governed runtime path
- AND incomplete runtime slices MUST remain visible as implementation gaps

#### Scenario: governance execution remains adapter-backed

- GIVEN a governed transition needs scanning, mutation, proof execution, Chronicle persistence, or
  projection publishing
- WHEN the governance runtime executes the transition
- THEN each effectful capability MUST be injected as a replaceable adapter
- AND the governance package MUST own semantic composition rather than CLI, MCP, CI, or tool
  surfaces reimplementing governance logic locally

### Requirement: Current Epoch Uses Python 3.12 Implementation Boundaries

The current epoch MUST use Python 3.12-compatible syntax and the active package topology after the
Python-floor activation gate changes the implementation contract.

#### Scenario: P312 targets stay target design before activation

- GIVEN a target-design document selects Python `>=3.12` technologies, package repartition,
  destructive root layout changes, or modern-only tooling
- WHEN current-epoch implementation work is planned or executed
- THEN those selections MAY become implementation inputs only after a scoped OpenSpec and proof
  close the relevant activation gates
- AND current tracked Python code MUST continue to satisfy the Python 3.12 epoch policy
- AND root `scripts/` surfaces MUST NOT be recreated as implementation shortcuts

### Requirement: Dual-Rail Public Experience Uses Profiles Packs Modes And Evidence

The public governance and capability experience MUST expose profiles, packs, explicit run modes,
proof, and evidence rather than requiring users to understand internal package topology, carrier
files, or adapter wiring before they can declare useful work.

#### Scenario: users can operate through the shared mental model

- GIVEN a user wants to govern a project or run a capability
- WHEN the user enters through CLI docs, command output, or the Python API
- THEN the primary flow MUST be explainable as `Declare -> Compile -> Run -> Prove -> Evolve`
- AND advanced internal objects MAY be visible for inspection but MUST NOT be required as the first
  authoring concept

#### Scenario: external project governance uses profiles rather than repo topology

- GIVEN a target project does not use the di-effect package layout or command plane
- WHEN di-effect governance is applied to that project
- THEN the governance runtime MUST use project profiles, subject maps, policy profiles, proof
  profiles, and evidence sinks to adapt to that project
- AND it MUST NOT assume the target project has adopted this repository's internal topology

### Requirement: Mutation-Capable Governance Requires Coordination Preflight Closure

Governance runtime modes that can mutate, block, or auto-apply changes MUST depend on bounded
coordination carriers and fail-closed mutation preflight.

#### Scenario: block or auto mode is not promoted over unsafe coordination state

- GIVEN live coordination carriers are unbounded, stale presence can remain live, peer dirty
  worktrees are not detected, or mutation-disabled state is not projected
- WHEN a governance runtime implementation is planned or documented
- THEN observe/advise behavior MAY be developed
- BUT block or auto mutation behavior MUST NOT be reported as promotable runtime support
- UNTIL coordination carrier bounding, stale-presence archival, dirty-peer preflight, and
  mutation-disabled enforcement are closed into the current branch

### Requirement: Kernel Defines One Universal Transition Substrate

The repository kernel MUST define governance and capability work as profiles over one transition
substrate rather than as separate semantic kernels.

#### Scenario: governance and capability share the same transition chain

- GIVEN a governance transition or a capability transition is authored
- WHEN the transition is normalized for planning, execution, proof, or memory
- THEN it MUST be explainable through:
  `intent -> subject -> contract -> artifact or IR -> plan -> Effect or Computation -> backend ->
  evidence -> Chronicle -> evolution`
- AND governance and capability distinctions MUST describe subject ownership and profile behavior
  rather than separate metaphysics

#### Scenario: public experience compresses internal topology

- GIVEN a user wants to govern a repo, govern another project, or run a capability pack
- WHEN they enter through CLI, MCP, docs, or Python API
- THEN the primary experience MUST be expressible as `Declare -> Compile -> Run -> Prove -> Evolve`
- AND package topology, carrier files, and backend-specific payloads MUST remain advanced inspection
  surfaces rather than first-contact concepts

### Requirement: Profiles And Packs Are The Runtime Context Boundary

The repository kernel MUST let governance and capability transitions resolve human-facing profile
and pack context without requiring users to understand package topology or backend ownership.

#### Scenario: runtime context resolves without changing transition semantics

- GIVEN a transition plan has already been built from a governance or capability declaration
- WHEN a profile or pack manifest is applied
- THEN the runtime context MAY resolve mode, profile id, pack id, proof ids, command refs, evidence
  sink refs, owner surfaces, and metadata
- AND it MUST NOT replace the underlying transition contract, artifact hashes, or semantic subject
  ownership

#### Scenario: profile and pack contracts stay provider-neutral

- GIVEN a governance pack or capability pack is presented to a user, CLI, MCP, or agent surface
- WHEN the pack is normalized for runtime planning
- THEN its manifest MUST name repository-owned subject kinds, contract ids, owner surfaces,
  entrypoint refs, default mode, proof ids, and metadata
- AND provider-specific engines or portals MUST remain downstream bindings rather than profile or
  pack truth

#### Scenario: external project governance compiles into transition profile context

- GIVEN an external project has a project profile, subject map, policy profile, proof profile, and
  evidence sink
- WHEN the project is prepared for governance runtime planning
- THEN those rows MUST project into the shared transition profile contract with profile id, roots,
  subject refs, mode, allowed interventions, proof ids, proof commands, evidence sink refs, and
  metadata
- AND the projection MUST NOT scan, mutate, execute commands, or write evidence by itself

#### Scenario: external project governance reaches observe planning runtime

- GIVEN an external governance profile has roots, subject ids, owner surfaces, proof commands, and
  evidence sink refs
- WHEN the profile is run in observe or advise mode
- THEN the runtime MUST build a governance intent, resolve profile-backed subjects, apply the
  transition profile, select replay commands, and return a transition outcome
- AND the runtime MUST continue to mark mutation as not executed
- AND scanner, advice, proof, evidence, Chronicle, and projection execution MUST remain not executed
  unless explicit observe/advise runtime adapters are injected and return refs

#### Scenario: external project governance has a command-plane entrypoint

- GIVEN an external governance profile is stored as a local JSON document
- WHEN `repo governance external-run` is invoked in observe or advise mode
- THEN the command MUST load the external profile, run the external governance runtime, and emit a
  structured outcome summary
- AND filesystem-backed scanner, advice, proof, evidence, Chronicle, and projection adapters MUST
  run only when explicitly requested by the operator

### Requirement: Current Epoch Keeps LTS Topology Separate From Terminal Topology

The kernel MUST keep Python 3.12 epoch implementation truth separate from P312 terminal target
design until an explicit activation gate changes the Python floor and package topology.

#### Scenario: terminal package names stay target design before Gate B

- GIVEN a design names terminal packages such as `di-effect-kernel`, `di-effect-artifacts`,
  `di-effect-control`, `di-effect-proof`, `di-effect-agents`, or `di-effect-dev`
- WHEN current LTS implementation work is planned
- THEN those names MUST remain target design
- AND the current implementation MUST keep using existing package owners unless a governed
  epoch-compatible slice moves semantics without changing the Python floor

#### Scenario: target frameworks do not become LTS support claims

- GIVEN target design names modern backends or frameworks such as Pants, Dagger, CEL, CUE,
  SeaTunnel, DolphinDB, OpenMetadata, OpenLineage, or a Python `>=3.12` toolchain
- WHEN docs, specs, CLI output, or tests describe current support
- THEN they MUST classify those choices as target design, pilot, or membrane candidates unless
  current code and proof show active support
- AND current Python 3.12+ code MUST NOT depend on P312-only syntax or APIs

### Requirement: Terminal Objects Require Evidence And Deletion Arguments

New first-class kernel objects MUST either preserve an existing anchor, remove an older mechanism,
cap a real cost, or express a missing semantic category with executable proof.

#### Scenario: new object proposal records deletion or cost reduction

- GIVEN a design proposes a durable object such as `RolePlan`, `HandoffPacket`, `EvidenceBundle`,
  `ArtifactEnvelope`, or `ProjectProfile`
- WHEN the object is added to kernel, contracts, governance, capability, or agent surfaces
- THEN the proposal MUST state what complexity, carrier, prompt context, runtime duplication, or
  backend coupling the object removes or caps
- AND the object MUST include an owner and proof closure before implementation promotion

### Requirement: Governance Runtime Completeness Is Not Overclaimed

The kernel MUST distinguish planning support from full governance runtime support.

#### Scenario: planning Effect does not imply full runtime

- GIVEN governance code can build a `GovernancePlan`
- WHEN docs, CLI output, or design artifacts describe governance support
- THEN they MUST NOT claim complete runtime support until scanning, mutation or advice, proof
  execution, evidence publication, Chronicle persistence, and projection publication have a governed
  path
- AND observe, advise, block, and auto modes MUST be described separately

#### Scenario: observe and advise planning envelope is labeled as incomplete runtime

- GIVEN a governance runtime can lower a `GovernancePlan` into `TransitionPlan`, `TransitionRun`,
  `EvidenceBundle`, and `TransitionOutcome` records
- WHEN that runtime has no explicit scanner, advice-producer, proof-runner, Chronicle-writer, or
  projection-publisher adapters injected
- THEN its output MUST record the runtime scope as planning
- AND it MUST explicitly mark mutation and proof execution as not executed
- AND block or auto behavior MUST remain unsupported until coordination preflight and rollback
  evidence are closed

#### Scenario: optional observe and advise adapters remain explicit and ref-based

- GIVEN a governance runtime has explicit scanner, advice-producer, proof-runner,
  evidence-publisher, Chronicle-publisher, or projection-publisher adapters injected
- WHEN observe or advise planning succeeds
- THEN adapter invocation MUST happen only after the planning outcome exists
- AND adapter outputs MUST be represented as refs merged into the evidence bundle, run backend refs,
  and outcome metadata
- AND missing adapters MUST preserve planning-only behavior
- AND concrete IO adapters MUST run only when explicitly injected and MUST return replayable refs to
  the produced evidence
- AND filesystem-backed adapters MUST stay bounded to state snapshots, advice JSON, explicit proof
  command results, evidence bundle JSON, Chronicle-ready event JSON, and projection JSON
- AND injected adapters MUST NOT enable mutation, block mode, auto mode, rollback, or provider
  persistence as default runtime behavior

### Requirement: Gate A Runtime Payloads Are Stable And Honest

Gate A transition runtime outputs MUST expose stable schema identity, compact summary support, and
explicit unsupported-mode posture with bounded evidence/advice refs so humans and agents can consume
observe/advise runs without treating local artifacts as provider state or implying mutation, block,
auto, or rollback support.

#### Scenario: external governance JSON carries Gate A posture

- GIVEN an external governance profile is run through observe or advise mode
- WHEN `di-effect repo governance external-run` emits JSON
- THEN the payload MUST include a Gate A schema version
- AND it MUST preserve run id, plan id, profile id, subject ids, backend refs, evidence refs, and
  advice refs when present
- AND it MUST include runtime support flags that mark mutation, block, auto, and rollback as
  unsupported unless those capabilities are implemented by a later governed change
- AND it MUST state whether advice production and proof execution actually ran through injected
  adapters

#### Scenario: summary output stays compact and evidence-oriented

- GIVEN a user or agent requests compact output
- WHEN `di-effect repo governance external-run --output summary` completes
- THEN the command MUST emit a bounded summary with schema, status, profile, mode, subjects,
  evidence-ref count, mutation execution state, advice production state, and proof execution state
- AND it MUST reference evidence by path rather than embedding full evidence payloads

#### Scenario: filesystem adapter payloads identify their schema

- GIVEN filesystem runtime adapters write state, advice, proof, evidence, Chronicle-ready event, or
  projection JSON
- WHEN those files are inspected outside the running process
- THEN each file MUST include a schema version for its adapter payload type
- AND that schema version MUST NOT imply provider persistence or mutation support

#### Scenario: filesystem advice payloads expose bounded next-action rows

- GIVEN a filesystem advice adapter writes an advice JSON artifact
- WHEN the artifact is inspected by a human, agent, or external governance caller
- THEN its recommendation rows MUST preserve existing action and confidence fields
- AND each row MUST include bounded evidence-anchored next-action context suitable for handoff
- AND the rows MUST keep provider execution, provider persistence, mutation, rollback, block mode,
  and auto mode unsupported

### Requirement: Transition Pack Catalog Exposes The Dual Rail Surface

The kernel command plane MUST expose a discovery-only transition pack catalog over the current
governance and capability pack manifests so users and agents can start from profiles, packs, modes,
and evidence rather than package topology.

#### Scenario: public catalog lists both rails

- GIVEN current LTS governance and capability pack builders exist
- WHEN `di-effect repo transition packs` is invoked
- THEN the command MUST list current governance and capability packs through one catalog
- AND the output MUST include each pack id, rail, default mode, subject kinds, contract ids, owner
  surfaces, entrypoint refs, proof ids, evidence sink refs, and metadata
- AND the command MUST state the shared mental model as
  `Declare -> Compile -> Run -> Prove -> Evolve`

#### Scenario: catalog does not imply execution

- GIVEN a pack appears in the transition pack catalog
- WHEN a user, agent, CLI, or MCP surface consumes the catalog
- THEN the catalog MUST be treated as discovery and explanation only
- AND it MUST NOT imply mutation, provider execution, proof execution, rollback, or provider
  persistence unless a later governed runtime path implements those actions

#### Scenario: readiness projection reports current support and gaps

- GIVEN current governance and capability transition pack manifests exist
- WHEN `di-effect repo transition readiness` is invoked
- THEN the command MUST emit a read-only readiness projection derived from those pack manifests
- AND the projection MUST report current profile, plan, run, workcell, local proof/evidence, and
  capsule support separately from unsupported provider, mutation, rollback, block, and auto support
- AND the projection MUST include next implementation slices for adapter-backed observe/advise,
  mutation-gate promotion, and target-topology activation

#### Scenario: readiness projection is not execution authority

- GIVEN a pack appears in the readiness projection
- WHEN a user, agent, CLI, or MCP surface consumes that projection
- THEN the projection MUST NOT execute profiles, proofs, providers, filesystem adapters, branch
  operations, or mutations
- AND it MUST NOT imply provider execution, provider persistence, rollback, block, or auto support
  until later governed changes implement those runtime paths

#### Scenario: readiness can emit a next-slice capsule

- GIVEN `di-effect repo transition readiness` can emit the full readiness payload
- WHEN the caller passes `--capsule`
- THEN the command MUST emit a compact read-only next-slice capsule
- AND the capsule MUST include selected slice id, rail, summary, required closure, current pack
  counts, unsupported runtime actions, target-only boundaries, validation commands, and a next
  action
- AND the capsule MUST NOT execute profiles, proofs, providers, filesystem adapters, branch
  operations, or mutations

#### Scenario: catalog and readiness project capability contracts without executing runtime

- GIVEN current capability pack manifests are available
- WHEN `di-effect repo transition packs --rail capability --output json` or
  `di-effect repo transition readiness --rail capability --output json` is invoked
- THEN the payload MUST include capability-pack contract projections derived from the manifests
- AND the projection MUST remain read-only
- AND the command MUST NOT execute profiles, proofs, providers, filesystem adapters, branch
  operations, or mutations

### Requirement: Gate A Profiles Are Statically Explainable

The kernel command plane MUST provide a static explanation surface for Gate A transition profiles so
users and agents can inspect profile-to-pack selection, proof and evidence declarations, and
unsupported runtime actions before executing observe or advise runtime commands.

#### Scenario: profiles can be checked with next actions

- GIVEN an external governance profile or shared `TransitionProfile` JSON file exists
- WHEN `di-effect repo transition profile-check --profile <profile.json>` is invoked
- THEN the command MUST load and statically explain the profile through the same pack selection path
- AND it MUST report status, diagnostics, selected pack, and next actions without executing or
  writing anything

#### Scenario: shared profile pack identity is first class

- GIVEN a shared `TransitionProfile` mapping declares `pack_id`
- WHEN the profile is coerced, explained, checked, planned, or run
- THEN the first-class `pack_id` MUST drive current pack selection unless an explicit CLI `--pack`
  override is supplied

#### Scenario: provider-neutral transition plans can be built from profiles

- GIVEN a statically ready external governance or shared transition profile
- WHEN `di-effect repo transition plan --profile <profile.json>` is invoked
- THEN the command MUST emit a provider-neutral transition plan payload with profile id, pack id,
  rail, mode, subjects, contracts, proofs, evidence sinks, runtime posture, and diagnostics
- AND it MUST NOT execute proofs, providers, filesystem adapters, or mutations

#### Scenario: controlled transition runs remain side-effect constrained

- GIVEN a statically ready external governance or shared transition profile
- WHEN `di-effect repo transition run --profile <profile.json> --mode observe` or `--mode advise` is
  invoked
- THEN the command MUST emit a run and outcome payload backed by the provider-neutral transition
  contracts
- AND the payload MUST state that proof execution, provider execution, provider persistence,
  Chronicle writing, projection publication, and mutation did not execute
- AND unsupported block, auto, mutation, rollback, provider execution, and provider persistence
  modes MUST be rejected or reported before execution

### Requirement: Local Filesystem Apply Closure

The shared transition runtime MUST support an explicit local filesystem apply closure that writes a
bounded state snapshot and advice JSON, executes declared proof commands, and writes local evidence,
Chronicle-ready event, and projection JSON without executing providers, persisting provider state,
mutating repository files outside the explicit evidence sink, rolling back, or promoting block or
auto behavior.

#### Scenario: apply runs only through explicit filesystem closure

- GIVEN a transition profile resolves to a current governance or capability pack that supports
  `apply`
- WHEN
  `di-effect repo transition run --profile profile.json --effect-level apply --filesystem-runtime`
  is invoked
- THEN the runtime MUST execute only the local filesystem adapter closure selected by the profile
- AND it MUST write bounded state snapshot and advice JSON refs before the proof/evidence closure
- AND it MUST execute only the profile's declared local proof commands
- AND it MUST write local evidence, Chronicle-ready event, and projection JSON
- AND it MUST report state scanning, advice production, proof, evidence, Chronicle, and projection
  side effects as executed
- AND it MUST report provider execution, provider persistence, mutation, rollback, block, and auto
  behavior as not executed or unsupported

#### Scenario: apply remains blocked without filesystem runtime

- GIVEN a transition profile resolves to a current governance or capability pack that supports
  `apply`
- WHEN `di-effect repo transition run --profile profile.json --effect-level apply` is invoked
- THEN the controlled transaction MUST block before state, advice, proof, evidence, Chronicle,
  projection, provider, or mutation side effects
- AND the diagnostics MUST state that apply requires explicit local filesystem runtime

### Requirement: Transition Runs Publish Compact Workcells

Controlled transition run payloads MUST include a compact workcell projection that preserves rail,
pack, profile, mode, effect level, runtime closure, subject refs, contracts, proof ids, evidence
refs, Chronicle event, state/advice execution flags, and side-effect semantics for agent and human
consumption.

#### Scenario: workcell exposes actual local runtime semantics

- GIVEN a transition profile succeeds through the local filesystem apply or advise closure
- WHEN the run payload is rendered as JSON
- THEN `transition_workcell` MUST include the selected rail, pack, profile, subject refs, contracts,
  proof ids, evidence refs, and runtime closure
- AND it MUST expose role-specific state and advice refs when those artifacts were produced by the
  local observe/advise runtime
- AND the run payload MUST include refs to persisted workcell and capsule artifacts written under
  the selected local evidence sink
- AND its semantics MUST mark state scanning, advice production, evidence, Chronicle, and projection
  as executed
- AND its semantics MUST mark proof as executed only when proof refs were produced by local proof
  commands
- AND its semantics MUST mark provider execution, provider persistence, and mutation as not executed

#### Scenario: workcell remains available for projection-only runs

- GIVEN a transition profile runs with dry-run or projection-only advise effect level
- WHEN the run payload is rendered as JSON
- THEN `transition_workcell` MUST still identify the selected plan and run context
- AND its semantics MUST keep all actual side-effect flags false

#### Scenario: transition run emits agent context capsule

- GIVEN a controlled transition run has produced a workcell
- WHEN the caller requests the capsule view
- THEN the runtime MUST emit a smaller transition context capsule with rail, pack, profile, mode,
  effect level, runtime closure, subjects, contracts, proof set ids, evidence refs, state/advice
  refs, state/advice execution flags, provider membrane status, mutation status, and next action
- AND local filesystem apply or advise capsules MUST include deep-context refs to the persisted
  workcell artifact when that ref exists
- AND the capsule MUST NOT change run authority or imply provider execution, mutation, rollback,
  block mode, or auto mode

### Requirement: Transition Runtime Provides Workcell-First Context

The transition runtime MUST provide a compact workcell projection as a first-class consumption
surface for humans and agents.

#### Scenario: workcell command emits compact transition context

- GIVEN a governance or capability transition profile is ready
- WHEN the operator invokes the workcell surface
- THEN the command MUST emit a compact payload with model, rail, pack, profile, mode, effect level,
  plan id, run id, status, subject refs, contract refs, proof ids, evidence refs, Chronicle event,
  provider membrane, and side-effect semantics
- AND it MUST build that payload from the same transition planning/run records as the full run
  payload

### Requirement: Current LTS Keeps P312 Preparation Non-Executable

The kernel MUST keep Python 3.12+ target architecture preparation separate from current Python 3.12
epoch implementation.

#### Scenario: target engines remain downstream in current-LTS profile scenarios

- GIVEN a profile scenario mentions the quant data-platform target domain
- WHEN current-LTS CLI or JSON output describes support
- THEN it MUST state that current support is profile-driven planning plus local proof/evidence
  closure
- AND it MUST NOT claim SeaTunnel, DolphinDB, Temporal, OpenMetadata, OpenLineage, Pants, Dagger, or
  Python 3.12+ execution support unless a current implementation and proof exist

#### Scenario: archived extraction material does not activate target runtime material

- GIVEN archived planning or closeout evidence mentions post-LTS or target runtime material
- WHEN current-LTS CLI or JSON output describes support
- THEN the material MUST remain evidence-only until current implementation and proof lanes exist
- AND the current LTS runtime MUST NOT depend on target-backend, provider-execution, or Rust
  hot-path selections from that material

### Requirement: Transition Advice Cards Surface Actionable Rows

Transition advice read surfaces MUST resolve local advice artifact refs into bounded actionable
cards without making advice rows authoritative execution plans.

#### Scenario: advice card resolves bounded recommendation rows

- GIVEN a successful local filesystem transition apply run produced one or more advice refs
- WHEN a human or agent requests the transition advice card
- THEN the card MUST include the source advice refs, bounded recommendation rows, evidence anchors,
  replay hints, and unsupported-action posture
- AND the card MUST expose one selected next action derived from the bounded advice rows
- AND the card MUST NOT embed full evidence payloads inline
- AND the card MUST NOT authorize provider execution, provider persistence, mutation, rollback,
  block mode, or auto mode

#### Scenario: advice card fails closed without advice rows

- GIVEN a transition run has no readable advice recommendation rows
- WHEN the advice card is rendered
- THEN the card MUST expose a non-ready status that identifies missing, unreadable, or empty advice
  input
- AND the card MUST NOT invent replay commands or provider actions

### Requirement: Tao Convergence Projection Preserves Four Anchors

Global convergence projections MUST preserve Tao, Subject, Transition, and Chronicle as the only
kernel anchors while treating DI, Effect, OpenSpec, capability packs, gates, capsules, and proofs as
derived grammar.

#### Scenario: DI and Effect remain derived grammar

- GIVEN a global execution capsule reports repository convergence posture
- WHEN it describes DI, Effect, OpenSpec, capability packs, or gates
- THEN the payload MUST keep the Tao anchor set limited to Tao, Subject, Transition, and Chronicle
- AND DI and Effect MUST be described as derived grammar for subject assembly and transition
  semantics rather than as new anchors

#### Scenario: convergence chain stays executable

- GIVEN a Tao convergence projection is emitted
- WHEN an agent reads the chain model
- THEN it MUST expose
  `tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`
- AND each projected continuation row MUST classify itself under that chain instead of introducing a
  parallel lifecycle authority

### Requirement: Python 3.12 Target Architecture

The active repository target architecture MUST assume Python `>=3.12` and MUST treat legacy
compatibility surfaces as migration residue rather than equal-authority design targets.

#### Scenario: active target runtime is Python 3.12 plus

- GIVEN maintainers define new architecture or migration work
- WHEN they choose runtime assumptions or new dependency surfaces
- THEN they MUST optimize for Python `>=3.12`
- AND they MUST NOT add new design work solely to preserve removed-runtime compatibility

### Requirement: Role Algebra Module Layout

Implementation lanes in the target architecture MUST classify new or moved code by the repo-wide
role algebra before code work starts and MUST NOT encode hidden hierarchy in suffix-heavy filenames
or module names.

#### Scenario: module placement follows role algebra

- GIVEN a lane proposes a new package, module, app, crate, action, stack, DSL, or framework binding
- WHEN the lane defines its implementation plan
- THEN it MUST classify the touched family as owner, artifact, lowerer, surface, membrane,
  projection, or proof
- AND it MUST record whether the existing owner can absorb the concern before creating a new unit
- AND it MUST choose a semantic cluster, owner slice, or role membrane instead of creating an
  unbounded suffix-chain name

### Requirement: Mechanism Before Instance

Repeated implementation pressure MUST be resolved as a reusable mechanism or retired overlap before
local one-off code is added.

#### Scenario: repeated pattern does not create local mini framework

- GIVEN a lane observes repeated state, flow, pipeline, docsops, CI, ingest, metadata, compute, or
  scheduler logic
- WHEN it proposes implementation work
- THEN it MUST first evaluate existing owners, shared artifacts, selected framework anchors, and
  role membranes
- AND it MUST NOT introduce a repo-local mini-framework when a selected upstream role anchor plus a
  thin membrane can satisfy the generic mechanism

### Requirement: Cognitive Economy Gate

New languages, DSLs, module systems, framework-owned ontologies, and toolchain surfaces MUST prove
net simplification before promotion.

#### Scenario: new surface proves cognitive economy

- GIVEN a lane proposes a new language, DSL, schema calculus, framework ontology, module system, or
  toolchain surface
- WHEN the surface is reviewed
- THEN the proposal MUST name formatter, validator, IDE or editor support, CI gate, agent
  readability posture, and downgrade path back to repo-owned artifacts
- AND it MUST prove that the new surface removes more enduring complexity than it adds across
  implementation, review, onboarding, recovery, and human-plus-agent operation

### Requirement: Kernel Specifications Stay Formatter-Stable

Kernel specifications MUST remain in repository Markdown formatter output form so full closure
profile runs do not leave repeated live-spec formatting drift in task or coordination worktrees.

#### Scenario: full closure profile normalizes kernel spec structure

- GIVEN a live `kernel` OpenSpec specification participates in full closure profile validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected kernel specification MUST be normalized with `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `kernel` OpenSpec delta before
  local closeout
