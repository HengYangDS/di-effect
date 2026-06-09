# Tasks: transition-kernel-terminal-design

---

## Status

- State: archived
- Progress: 58/58 completed
- Last Updated: 2026-05-16

---

## Change Preparation

- [x] 0.1 Confirm current `dev` status, HEAD, retained worktrees, and dirty peer state.
- [x] 0.2 Confirm the canonical command entrypoint is the repo-local `./di-effect` launcher when
  `di-effect` is not in PATH.
- [x] 0.3 Create a linked `task/*` worktree from clean `dev` for tracked design changes.
- [x] 0.4 Read current Tao, kernel, package ontology, runtime floor portability, dual-rail design, and
  coordination-preflight design.
- [x] 0.5 Read current core, governance, data, orchestration, and contract code evidence.
- [x] 0.6 Read selected `extraction corpus` target-design artifacts and classify absorbable vs non-current
  material.

---

## Design Landing

- [x] 1.1 Add the terminal design proposal.
- [x] 1.2 Add the terminal design and landing route with fact boundary, object model, epoch plan,
  agentic coordination model, capability path, package route, proof model, and work estimates.
- [x] 1.3 Review the design for overclaiming current runtime support.
- [x] 1.4 Review the design for accidental P312-current-fact leakage.
- [x] 1.5 Review the design for governance-only bias and missing capability rail obligations.

---

## Spec Deltas

- [x] 2.1 Add `kernel` delta requirements for the universal transition kernel and epoch boundary.
- [x] 2.2 Add `agent-surface-contracts` delta requirements for agentic transition coordination and
  token-economical capsules.
- [x] 2.3 Add `control-plane-coordination` delta requirements for one coordinator, dirty-peer
  preflight, and bounded handoff/capsule carriers.
- [x] 2.4 Add `data-platform` delta requirements for quant/ML capability subjects over the shared
  transition kernel.
- [x] 2.5 Add `pipeline-ir` delta requirements for declaration lowering, backend membranes, and
  proof/evidence binding.

---

## Implementation

- [x] 3.1 Add LTS-compatible transition runtime contract objects for artifacts, plans, runs,
  evidence bundles, and Chronicle-ready outcomes.
- [x] 3.2 Keep the implementation under current `di-effect-contracts` ownership rather than moving
  packages or using terminal P312 package names.
- [x] 3.3 Add focused unit coverage for normalization, id derivation, mode/status validation,
  artifact coercion, evidence defaults, and Chronicle-ready outcome construction.
- [x] 3.4 Add a governance planning-to-runtime bridge that lowers `GovernancePlan` into the shared
  `TransitionPlan` contract for observe/advise runtime work.
- [x] 3.5 Add a capability planning-to-runtime bridge that lowers `PipelinePlan` plus IR/CAS
  artifacts into the shared `TransitionPlan` contract.
- [x] 3.6 Add LTS-compatible transition profile and pack manifest contracts under a semantic runtime
  context subpackage rather than flattening the runtime root.
- [x] 3.7 Apply profile and pack manifest resolution to the governance and data runtime-plan
  bridges.
- [x] 3.8 Add a `GovernanceTransitionRuntime` observe/advise planning envelope that returns
  `TransitionOutcome` records with evidence and Chronicle-ready event payloads while explicitly
  recording that mutation and proof execution did not run.
- [x] 3.9 Add a compiled-orchestration-source planning-to-runtime bridge that lowers
  `CompiledOrchestrationSource` into `TransitionPlan` plus artifact and pack-manifest context before
  provider adapter projection.
- [x] 3.10 Add external project governance profile contracts for project shape, subject maps,
  policy, proof, evidence sinks, and transition-profile projection.
- [x] 3.11 Add an external project governance observe/advise runtime bridge that turns an external
  profile into governance intent, subject resolution, runtime profile, and planning outcome.
- [x] 3.12 Add an orchestration projection-bundle planning-to-runtime bridge that lowers provider
  projection bundles into transition plans and artifacts before provider execution.
- [x] 3.13 Add optional governance observe/advise runtime adapters for state scanning, proof
  running, evidence publishing, Chronicle publishing, and projection publishing as injected
  ref-emitting boundaries after planning outcome construction.
- [x] 3.14 Pass optional governance runtime adapters through the external project governance runtime
  builder and runner so non-`di-effect` project profiles can use the same observe/advise adapter
  boundary.
- [x] 3.15 Add a local filesystem adapter family for bounded state snapshots, explicit proof command
  results, `EvidenceBundle` JSON, Chronicle-ready event JSON, and compact projection JSON only when
  explicitly injected into the observe/advise governance runtime.

---

## Validation

- [x] 4.1 Run `./di-effect repo openspec check change-completeness`.
- [x] 4.2 Run `./di-effect repo openspec official validate --changes`.
- [x] 4.3 Run `./di-effect repo check portability runtime-floor --changed-only`.
- [x] 4.4 Run targeted transition runtime contract tests.
- [x] 4.5 Run `git diff --check`.
- [x] 4.6 Run targeted `ruff check` and `ruff format --check` for changed contract/test files.
- [x] 4.7 Run changed-only governed Python and module layout checks.
- [x] 4.8 Rerun OpenSpec validation after adding the implementation slice.
- [x] 4.9 Review the final diff for root `scripts/`, forwarding shells, and non-LTS implementation
  claims.
- [x] 4.10 Run targeted governance runtime-plan bridge tests.
- [x] 4.11 Run targeted pipeline runtime-plan bridge tests.
- [x] 4.12 Run targeted combined tests for transition profiles, governance runtime, and pipeline
  pack-manifest resolution.
- [x] 4.13 Run targeted `ruff check` and `ruff format --check` for the new runtime context,
  governance runtime, bridge, and test files.
- [x] 4.14 Rerun `./di-effect repo check portability runtime-floor --changed-only` after profile/runtime
  implementation.
- [x] 4.15 Rerun changed-only governed Python and module-layout checks after moving profile
  contracts into a semantic subpackage.
- [x] 4.16 Run targeted compiled-orchestration runtime-plan tests plus ruff, runtime-floor, governed Python,
  and module-layout checks for the orchestration capability bridge.
- [x] 4.17 Run targeted external governance profile tests plus ruff, runtime-floor, governed Python, and
  module-layout checks for the external profile contracts.
- [x] 4.18 Run targeted external governance runtime tests plus ruff, runtime-floor, governed Python, and
  module-layout checks for the external runtime bridge.
- [x] 4.19 Run targeted projection-bundle runtime-plan tests plus ruff, runtime-floor, governed Python, and
  module-layout checks for the orchestration projection bridge.
- [x] 4.20 Run targeted governance runtime adapter tests plus ruff, runtime-floor, governed Python,
  module-layout, OpenSpec validation, and diff hygiene checks.
- [x] 4.21 Run targeted external governance adapter passthrough tests plus ruff, runtime-floor, governed
  Python, module-layout, OpenSpec validation, and diff hygiene checks.
- [x] 4.22 Run targeted filesystem runtime adapter tests plus ruff, runtime-floor, governed Python,
  module-layout, OpenSpec validation, and diff hygiene checks.

---

## Follow-up Implementation Slices

- [x] 5.1 Close or explicitly retain existing clean task worktrees by operator decision; keep
  `extraction corpus` as extraction corpus until extracted material is fully judged.
- [x] 5.2 Land coordination carrier/preflight closeout before mutation-capable governance.
- [x] 5.3 Implement concrete repository and external-project scanner, proof-runner,
  evidence-publisher, Chronicle-publisher, and projection-publisher adapters behind the optional
  governance runtime adapter boundary.
- [x] 5.4 Extend capability pack manifests and profile resolution from the current data pipeline,
  compiled orchestration source, and projection bundle lowering path through evidence sinks.
- [x] 5.5 Connect external project governance runtime to the command-plane CLI surface and a
  filesystem-backed non-`di-effect` project fixture.

## Deferred Follow-up Ledger

- The post-LTS P312 bridge branch remains intentionally deferred until Gate A freeze criteria are
  met; it is not part of this archived current runtime line closeout.
- The MCP projection for external governance runtime remains deferred until the MCP resource/tool
  owner surface is selected; it is not part of this archived terminal-design closeout.
