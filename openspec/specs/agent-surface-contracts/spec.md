# Agent Surface Contracts Specification

---

## Purpose

Backend-neutral repository agent entrypoints, shared workflow skills, canonical skill interfaces,
and neutral agent defaults.

---

## Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth. Rules-root closed lookup
taxonomies MUST project from the guide contract owner when they encode authority order, rule kernel
fields, coverage axes, header grammar, placement taxonomy, or entrypoint rows. Agent-guide closed
lookup taxonomies MUST project from the same guide contract owner when they encode authority order,
required-reading rows, agent rule surface taxonomy rows, or host wrapper rule projection rows. Agent
activation surfaces checked by the guide contract MUST reuse the native Markdown semantic
reference-label runtime for generic labels, semantic reference keys, and configured authority-target
labels.

#### Scenario: Python 3.12 epoch guidance does not preserve Python 3.12 epoch as active policy

- GIVEN the repository has completed the Python 3.12 epoch switch
- WHEN backend-neutral agent guidance describes compatibility boundaries
- THEN it MUST NOT state that `packages/di-effect-compat` or `.config/tooling/repo/py36_compat.toml`
  is the active repository-approved compatibility boundary
- AND it MUST direct future runtime compatibility work through governed epoch changes instead of
  Python 3.12 epoch wrappers

#### Scenario: rules coverage projection is generated from RepoOS ontology

- GIVEN `rules/README.md` contains the bounded `repoos:surface-coverage` projection block
- WHEN `di-effect repo ontology generate` runs in a checkout that has the rules root
- THEN the generator MUST refresh that bounded block from the tracked RepoOS ontology coverage rows
- AND it MUST preserve authored rules prose outside that bounded block
- AND `di-effect repo ontology generate --check` MUST report drift when the block no longer matches
  the ontology rows
- AND `di-effect control-plane check guide` MUST validate the same rendered projection rather than a
  separate copy of the coverage rendering logic

#### Scenario: rules Markdown classification is closed by the guide contract

- GIVEN a live Markdown document exists under `rules/`
- WHEN `di-effect control-plane check guide` evaluates the repository
- THEN the document MUST be classified as a base rule entrypoint, a declared `rule_surface`, or a
  path matched by `rule_contracts.path_globs`
- AND unclassified rules Markdown MUST be reported as a guide contract issue before merge
- AND the checker MUST derive the classification boundary from
  `.config/tooling/repo/agent_guide_contract.toml` rather than a second rules registry

#### Scenario: rules Markdown classification is mutually exclusive

- GIVEN a live Markdown document exists under `rules/`
- WHEN `di-effect control-plane check guide` evaluates the repository
- THEN the document MUST belong to at most one of the base rule entrypoint, declared `rule_surface`,
  or `rule_contracts.path_globs` categories
- AND overlapping classification MUST be reported as a guide contract issue before merge
- AND the checker MUST derive category membership from
  `.config/tooling/repo/agent_guide_contract.toml` rather than a second rules registry

#### Scenario: guidelines split-content taxonomy has one policy owner

- GIVEN live Markdown documents exist under `rules/guidelines/`
- WHEN `di-effect control-plane check guide` evaluates the repository
- THEN every guideline document MUST belong to exactly one of the declared index, decision,
  reference, or metadata categories
- AND category overlap or unclassified guideline documents MUST be reported as guide contract issues
  before merge
- AND guideline bundle source order MUST be derived from the same
  `.config/tooling/repo/agent_guide_contract.toml` taxonomy rather than a Python-only list

#### Scenario: active rules surfaces use semantic Markdown reference keys

- GIVEN an active Markdown document is a root agent entrypoint, a live `rules/` document, or
  `skills/README.md`
- WHEN semantic Markdown reference-label validation evaluates reference-style link definitions or
  reference-style link uses for that configured surface
- THEN generic placeholder keys such as `[ref-1]` MUST be reported before merge
- AND the allowed scope and generic key patterns MUST be derived from
  `.config/tooling/repo/doc_native_markdown.toml`
- AND historical or non-scoped Markdown documents MUST NOT be blocked by this active-surface rule

#### Scenario: active semantic reference keys use a prefix taxonomy

- GIVEN an active Markdown document is governed by semantic reference-key validation
- WHEN reference-style link definitions or reference-style link uses are evaluated
- THEN every accepted reference key MUST use `<prefix>-<meaning>`
- AND the allowed prefixes MUST be derived from `.config/tooling/repo/doc_native_markdown.toml`
- AND bare keys such as `[policy]` MUST be reported before merge even though they are not `[ref-N]`

#### Scenario: guideline indexes project from the taxonomy owner

- GIVEN the guideline taxonomy is declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN [rules/guidelines/README.md][guide-guidelines-index] or
  [rules/guidelines/reference/README.md][guide-guidelines-reference-index] lists guideline documents
- THEN those lists MUST be bounded docs auto-block projections
- AND the projections MUST derive from the configured guideline decision, metadata, and reference
  paths rather than hand-maintained Markdown lists
- AND docs auto-block validation MUST report drift before merge when the rendered indexes no longer
  match the taxonomy owner

#### Scenario: guideline entrypoint route projects from the taxonomy owner

- GIVEN the guideline taxonomy is declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN [rules/guidelines.md][guide-guidelines-entrypoint] renders activation route or role taxonomy
  content
- THEN those sections MUST be bounded docs auto-block projections
- AND the projections MUST derive from the configured guideline route-step and role-row metadata
  rather than hand-maintained Markdown tables
- AND docs auto-block validation MUST report drift before merge when the rendered entrypoint no
  longer matches the taxonomy owner

#### Scenario: rules root taxonomies project from the guide contract owner

- GIVEN the rules-root closed taxonomy rows are declared in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `rules/README.md` renders authority order, rule kernel fields, coverage axes, header grammar,
  placement taxonomy, or entrypoint rows
- THEN those sections MUST be bounded docs auto-block projections
- AND the projections MUST derive from the guide contract owner rather than hand-maintained Markdown
  tables or lists
- AND docs auto-block validation MUST report drift before merge when the rendered rules-root blocks
  no longer match the guide contract owner

#### Scenario: agent guide reading taxonomies project from the guide contract owner

- GIVEN the agent-guide authority and required-reading rows are declared in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `rules/agents/agents.md` renders authority order or required-reading content
- THEN those sections MUST be bounded docs auto-block projections
- AND the projections MUST derive from the guide contract owner rather than hand-maintained Markdown
  lists
- AND docs auto-block validation MUST report drift before merge when the rendered agent-guide
  reading blocks no longer match the guide contract owner

#### Scenario: agent rule surface taxonomy projects from the guide contract owner

- GIVEN the agent rule taxonomy is declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `rules/agents/agents.md` renders agent rule surface taxonomy content
- THEN that section MUST be a bounded docs auto-block projection
- AND the projection MUST derive from configured agent rule taxonomy role rows rather than a
  hand-maintained Markdown table
- AND docs auto-block validation MUST report drift before merge when the rendered agent guide no
  longer matches the taxonomy owner

#### Scenario: agent rule physical taxonomy mirrors the taxonomy owner

- GIVEN the agent rule taxonomy declares entrypoint, protocol, and directive path categories in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN live Markdown documents are stored under `rules/agents/`
- THEN every agent rule document MUST belong to exactly one declared category
- AND protocol documents MUST live under `rules/agents/protocol/`
- AND directive documents MUST live under `rules/agents/directives/`
- AND support rule documents MUST NOT remain directly under `rules/agents/`
- AND compatibility redirect documents at retired flat support paths MUST NOT be required for
  closeout

#### Scenario: AI Assistant rules are closed host projections

- GIVEN live Markdown documents exist under `.aiassistant/rules/`
- WHEN `di-effect control-plane check guide` evaluates the repository
- THEN every AI Assistant rule document MUST belong to exactly one declared host projection category
- AND the category membership MUST derive from `.config/tooling/repo/agent_guide_contract.toml`
- AND every projected rule MUST carry host-expected `apply: always` frontmatter
- AND every projected rule MUST point back to canonical repo instructions rather than claiming
  `.aiassistant` as repository truth
- AND retired Python 3.6 compatibility guidance MUST be rejected before merge

#### Scenario: AI Assistant rule taxonomy projects from the guide contract owner

- GIVEN the AI Assistant rule projection taxonomy is declared in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `.aiassistant/rules/README.md` renders host projection role content
- THEN that section MUST be a bounded docs auto-block projection
- AND the projection MUST derive from configured AI Assistant role rows rather than a
  hand-maintained Markdown list
- AND docs auto-block validation MUST report drift before merge when the rendered wrapper README no
  longer matches the guide contract owner

#### Scenario: active agent activation surfaces use canonical authority link labels

- GIVEN an active Markdown document is a root agent entrypoint, a live `rules/` document,
  `skills/README.md`, or a `.aiassistant/rules` host projection
- AND the document links to a target that has configured canonical visible labels in
  `.config/tooling/repo/doc_native_markdown.toml`
- WHEN `di-effect control-plane check guide` evaluates the repository
- THEN it MUST report raw path labels or other noncanonical visible labels for that target
- AND it MUST reuse the shared semantic reference-label runtime rather than adding a guide-local
  parser
- AND `.aiassistant/rules` documents MUST remain host projections that point back to canonical repo
  instructions instead of becoming authority surfaces

#### Scenario: machine-readable authority targets use semantic role labels

- GIVEN active agent and rules entrypoints link to machine-readable authority targets such as the
  tracked agent manifest or active directive payload
- WHEN `di-effect control-plane check guide` evaluates those surfaces
- THEN those targets MUST have configured canonical visible labels in
  `.config/tooling/repo/doc_native_markdown.toml`
- AND raw JSON path labels for those targets MUST be reported before merge
- AND the check MUST reuse the shared native Markdown reference-label runtime

#### Scenario: guide-contract authority labels are covered by canonical target policy

- GIVEN `.config/tooling/repo/agent_guide_contract.toml` declares authority rows, required-reading
  rows, placement rows, or role rows with a target path and visible label
- WHEN `di-effect control-plane check guide` evaluates the repository
- THEN every declared target/label pair MUST be present in
  `.config/tooling/repo/doc_native_markdown.toml` canonical target-label policy
- AND missing target rows or missing labels for an existing target MUST be reported before merge
- AND the checker MUST reuse the shared native Markdown reference-label policy rather than adding a
  guide-local link-label registry

#### Scenario: terminal style pilot rows preserve governance-fact transport membranes

- GIVEN a terminal implementation style pilot row describes changed-scope governance-fact bindings
- WHEN the row records injected handler refs for architecture evidence
- THEN the refs MUST name semantic handler binding roles rather than raw governance-fact transport
  literals
- AND architecture pilot rows MUST NOT be allowlisted as governance-fact transport owners
- AND the governance-fact access contract MUST fail before merge when a pilot row exposes the raw
  transport literal instead of the handler membrane role

### Requirement: Neutral Skill Interface Contract

Tracked repository skills MUST publish one backend-neutral canonical machine interface that any
supported backend can consume.

#### Scenario: Canonical skill interface uses a neutral path

- GIVEN a tracked skill publishes machine-readable agent metadata
- WHEN a maintainer inspects the canonical tracked interface
- THEN it MUST live at `skills/<skill>/agents/interface.yaml`
- AND the canonical file path MUST NOT encode a backend name

#### Scenario: Generated inventories keep the neutral interface path

- GIVEN the repository validates tracked skill inventories or manifests
- WHEN the canonical interface path is projected into those generated views
- THEN the inventory MUST keep the neutral `skills/<skill>/agents/interface.yaml` path
- AND backend-specific filenames MUST NOT become the tracked source of truth

#### Scenario: closeout commands stay synchronized across skill surfaces

- GIVEN a retained skill declares required closeout commands in its `SKILL.md`
- WHEN the skill activation contract or proof ledger describes that closeout path
- THEN those machine-readable surfaces MUST name the same required command family
- AND proof cases MUST validate newly required closeout command surfaces instead of leaving them as
  prose-only obligations

#### Scenario: post-check commands are covered by closure proof

- GIVEN a retained skill declares registered `di-effect` command families in activation contract
  `post_checks`
- WHEN the skill has a proof suite with `closure_validation` cases
- THEN every registered activation post-check command family MUST appear in closure validation
  `validation_commands`
- AND missing command coverage MUST be reported by the skill opportunity and proof gates before
  closeout

#### Scenario: quality-gate skill prefers cached policy profiles

- GIVEN the repository exposes named cached policy profiles through the command plane
- WHEN quality-gate skill guidance or proof closure commands describe changed-scope policy
  validation
- THEN they SHOULD prefer `di-effect policy run --profile fast-cached --working-tree-scope`
- AND raw `--mode fast` guidance SHOULD be framed as a fallback or profile-diagnosis surface
- WHEN hardened full-policy closure is required
- THEN guidance SHOULD prefer `di-effect policy run --profile full-cached`

#### Scenario: skill proof summary uses authority terminology for primary conflicts

- GIVEN `di-effect repo opportunity skill-proof` renders its Markdown summary
- WHEN it reports activation-contract conflicts among primary skill authorities
- THEN the visible summary label MUST use primary-authority terminology
- AND the machine summary MAY preserve existing stable JSON keys for compatibility until a governed
  schema migration changes them

#### Scenario: relation proof acceptance does not require bare owner wording

- GIVEN `.config/tooling/repo/skill_proofs.toml` includes a `composition_activation` or
  `conflict_resolution` case with acceptance statements
- WHEN skill-scan or skill-proof validates the proof suite
- THEN relation-boundary acceptance MAY satisfy the primary boundary requirement through `primary`
  or `authority` wording
- AND the proof-strength predicate MUST NOT require a bare `owner` token in active proof-surface
  code

### Requirement: Shared OpenSpec Workflow Skills Stay Agent-Agnostic

Tracked OpenSpec workflow execution MUST use official CLI semantics plus tracked shared workflow
skills that are independent of any vendor-specific wrapper root.

#### Scenario: Shared workflow skills are tracked once

- GIVEN the repository publishes tracked OpenSpec workflow skills
- WHEN a maintainer inspects the canonical workflow layer
- THEN the shared propose, apply, archive, and explore skills MUST live under `skills/openspec-*/`
- AND those skills MUST operate through official `openspec` CLI status, instruction, validation, and
  archive surfaces

#### Scenario: Repository guidance extends the shared workflow contract

- GIVEN the repository documents di-effect-specific OpenSpec conventions
- WHEN it references change propose, apply, archive, or explore behavior
- THEN it MUST anchor that guidance on the shared tracked skills plus the official CLI
- AND repository-specific guidance may extend but MUST NOT replace the shared workflow contract

### Requirement: Provider-Neutral Agent Defaults

Tracked backend-neutral agent defaults MUST live with the shared agent surface contract rather than
with control-plane state or provider boundaries.

#### Scenario: Agent identity fallback is generic

- GIVEN agentic workflow tooling runs without `AGENT_ID`
- WHEN it resolves the fallback identifier
- THEN it MUST use a backend-neutral default such as `agent-local`
- AND the emitted assumption or evidence MUST NOT encode a specific provider name

#### Scenario: Agentic workflow runtime provider resolution fails closed

- GIVEN agentic workflow tooling resolves a runtime provider for the selected work provider
- WHEN the work provider has no native runtime and no explicit supported runtime override is
  supplied
- THEN it MUST fail with a configuration error
- AND it MUST NOT route execution through a no-op runtime provider

#### Scenario: Handoff artifact root is generic

- GIVEN handoff recovery tooling resolves its default report root
- WHEN no override is supplied
- THEN it MUST write beneath `var/reports/agent_session_handoffs`
- AND governed checks and policy flags MUST use the same neutral default root

### Requirement: Propose Workflow Frontloads Subject And Reuse Decisions

Tracked shared propose workflow guidance MUST frontload stable `subject=` and explicit `reuse=`
decisions before proposal or delta-spec drafting begins.

#### Scenario: shared propose skill prompts routing preflight first

- GIVEN a maintainer or agent uses the tracked shared propose skill
- WHEN it prepares a new or existing change for drafting
- THEN it MUST resolve the stable `subject=` for each intended capability bullet first
- AND it MUST choose the explicit `reuse=` decision before drafting proposal or spec artifacts

#### Scenario: propose preflight stays anchored on official OpenSpec semantics

- GIVEN the repository publishes repo-local OpenSpec workflow guidance
- WHEN that guidance references propose behavior
- THEN it MUST keep official OpenSpec CLI status and instruction surfaces as execution authority
- AND it MUST NOT introduce a second proposal lifecycle outside the official CLI

### Requirement: Agentic Work Uses Transition Coordination Objects

Agentic programming surfaces MUST express work through transition coordination objects rather than
through hidden provider memory, long prompt transcripts, or chat-local state.

#### Scenario: agent task can be resumed without chat history

- GIVEN an agent receives a task in a governed collaboration session
- WHEN the agent pauses, hands off, or is replaced
- THEN the next actor MUST be able to resume from machine-readable intent, subject, role, proof,
  handoff, and evidence references
- AND provider chat history MUST NOT be the only source of safe-action context

#### Scenario: agent role authority stays bounded

- GIVEN one model performs more than one role on a small transition
- WHEN the transition is reviewed
- THEN build output, verification evidence, review recommendation, and Chronicle fact MUST remain
  separate objects
- AND narration from one role MUST NOT silently satisfy another role's proof obligation

#### Scenario: long-running agent batches persist bounded checkpoint state

- GIVEN an agent is executing a multi-phase repository task
- WHEN one or more phases complete and the next phase can be planned without human judgment
- THEN the agentic surface MUST persist a compact long-run checkpoint with schema identity, goal,
  phase rows, completed phase count, active phase, evidence refs, next action, and resume command
- AND the checkpoint MUST reference transition workcells, proof evidence, or artifact paths rather
  than embedding full chat transcripts or large logs
- AND the checkpoint MUST let a later agent resume without reading the full provider chat history

#### Scenario: long-run checkpoint does not imply hidden execution authority

- GIVEN `di-effect repo autonomy longrun` materializes a checkpoint
- WHEN it writes the latest checkpoint and JSONL event row
- THEN it MUST NOT execute proof commands, providers, subprocesses, mutations, rollback, branch
  operations, block mode, or auto mode
- AND any next action it emits MUST be advisory execution context for the acting agent rather than
  an implicit scheduler

#### Scenario: long-running agent batches can be resumed from checkpoint

- GIVEN a long-run checkpoint exists on disk
- WHEN an agent invokes `di-effect repo autonomy longrun --resume-from <checkpoint.json>`
- THEN the command MUST emit the checkpoint summary or JSON without writing a new checkpoint or
  event row
- AND the output MUST expose the active phase, next action, evidence refs, and resume command
- AND the agent MUST be able to continue from that output without reading the full provider chat
  transcript

#### Scenario: long-run checkpoint emits bounded continuation views

- GIVEN a long-run checkpoint exists or is being materialized
- WHEN an agent requests status, next-action, or capsule output
- THEN the emitted payload MUST remain bounded and machine-readable
- AND it MUST expose goal, role, active phase, next action, evidence refs, workcell refs, blockers,
  proof or validation commands, and closeout commands without embedding full transcripts or logs

#### Scenario: evidence gate is visible before continuation

- GIVEN a long-running phase declares required evidence refs or blockers
- WHEN the long-run capsule is emitted
- THEN the capsule MUST report whether the evidence gate is satisfied
- AND blocked or missing-evidence continuation MUST be visible to the next actor before automatic
  continuation is attempted

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional to
the current subject and proof closure.

#### Scenario: next action card is compact

- GIVEN a claimable or resumable agent task exists
- WHEN the default context capsule is generated
- THEN it MUST include a compact next action card with goal, allowed paths, proof command, and
  current blocker
- AND large logs, full board text, complete chat transcripts, and broad docs corpora MUST be
  referenced by artifact path or trace id instead of embedded by default

#### Scenario: deeper context is loaded by reference

- GIVEN the agent needs deeper context than the default capsule
- WHEN it requests L1 or L2 context
- THEN the capsule MUST expose subject cards, proof seeds, handoff packets, evidence bundles, file
  slices, or trace refs on demand
- AND loading deeper context MUST NOT mutate coordination state by itself

#### Scenario: long-run capsule can be loaded without deep context

- GIVEN a later agent resumes a long-running repository task
- WHEN it loads the long-run capsule
- THEN it MUST get the current role, owner surface, allowed paths, next action, proof commands,
  validation commands, blockers, assumptions, and artifact references
- AND deeper context MUST remain referenced by path rather than embedded by default

#### Scenario: transition readiness capsule carries the next implementation slice

- GIVEN a long-running agent needs to continue dual-rail implementation work
- WHEN it invokes `di-effect repo transition readiness --capsule --output json`
- THEN the payload MUST expose the next implementation slice without embedding the full readiness
  payload
- AND it MUST reference validation commands and blocked runtime actions explicitly
- AND deeper readiness details MUST remain available through the full readiness command

#### Scenario: readiness capsule carries capability contract refs

- GIVEN an agent continues the capability-pack-generalization slice from a readiness capsule
- WHEN it invokes `di-effect repo transition readiness --capsule --rail capability --output json`
- THEN each capability pack ref MUST include the capability-pack contract id
- AND it MUST include the runtime-plan boundary and required authoring fields
- AND deeper manifest details MUST remain available through the full catalog and readiness commands

#### Scenario: profile check carries compact capability contract ref

- GIVEN an agent checks a shared capability transition profile
- WHEN `di-effect repo transition profile-check --output json` emits a ready or warning payload
- THEN the payload MUST include a compact capability contract ref when a capability pack is selected
- AND the ref MUST include the contract id, runtime-plan boundary, and required profile fields
- AND deeper contract details MUST remain available through catalog, readiness, or profile
  explanation payloads

#### Scenario: profile-template summary names selected capability contract

- GIVEN an agent renders or inspects a shared capability profile template
- WHEN the summary output is emitted
- THEN it MUST include the selected capability contract id as a compact continuation ref
- AND deeper contract details MUST remain in JSON metadata rather than expanded into summary text

#### Scenario: global execution capsule combines continuation surfaces

- GIVEN a long-running agent needs to continue repository implementation after prior local slices
  have closed
- WHEN it invokes `di-effect repo autonomy execution-capsule --output json`
- THEN the payload MUST include compact coordination status, governance readiness, capability
  readiness, and design-prep queue refs
- AND coordination attention MUST block autocontinuation before any implementation slice is selected
- AND the payload MUST expose one selected next action authority
- AND deeper coordination, readiness, capability-readiness, and design-prep details MUST remain
  available through referenced commands instead of embedded full reports

#### Scenario: global execution capsule skips landed dual-rail slices

- GIVEN governance and capability readiness slices carry current-LTS landed status and evidence refs
- WHEN the global execution capsule selects the next action
- THEN it MUST skip those landed slices as implementation prompts
- AND it MUST expose remaining blocker refs for unsupported mutation, provider execution, rollback,
  and target topology
- AND it MUST select a bounded actionable design-prep slice when no unlanded current-LTS rail slice
  remains

#### Scenario: global execution capsule carries bounded coordination summary

- GIVEN coordination history contains stale, archived, or omitted peer information
- WHEN the global execution capsule is emitted
- THEN it MUST expose compact dirty/omitted worktree counts and storage/residue summary fields
- AND it MUST keep detailed coordination records behind deep context command refs

#### Scenario: global execution capsule carries a design-prep absorption batch

- GIVEN governance and capability readiness slices have landed for current LTS
- WHEN the global execution capsule selects a design-prep queue slice as the next action
- THEN the selected design-prep ref MUST include one bounded absorption batch with entry count,
  report ref, resolution policy ref, suggested task branch, preview paths, and omitted count
- AND the batch MUST declare that it does not mutate or delete the retained design-prep worktree
- AND detailed design-prep history MUST remain behind machine-readable report refs instead of
  expanded into capsule summary text

#### Scenario: global execution capsule reports terminal current-LTS posture

- GIVEN governance and capability readiness slices have landed for current LTS
- AND the retained design-prep queue has zero current-LTS actionable slices
- AND the visible terminal queue contains only deferred post-LTS entries
- WHEN the global execution capsule selects the next action
- THEN the capsule MUST set `next_action.kind` to `open-python312-epoch-transition`
- AND it MUST set `next_action.autocontinue_allowed` to true
- AND it MUST set `next_action.requires_human` to false
- AND it MUST expose the deferred post-LTS entry count and selected deferred pack candidate in
  bounded machine-readable fields

#### Scenario: global execution capsule carries deferred design-prep packs

- GIVEN governance and capability current-LTS readiness slices have landed
- AND the design-prep queue has zero current-LTS actionable slices
- WHEN `di-effect repo autonomy execution-capsule --output json` is emitted
- THEN the payload MUST include a bounded `design_prep_deferred_packs` ref with pack count, entry
  count, policy, report ref, and compact pack rows
- AND the summary output MUST expose deferred pack count and entry count without embedding the full
  retained design-prep history
- AND the deferred pack ref MUST NOT claim current-LTS support or mutate the retained design-prep
  worktree

#### Scenario: execution capsule keeps deeper next-wave context behind refs

- GIVEN the global execution capsule reports terminal current-LTS design-prep posture
- WHEN an agent needs deeper deferred or coordination context
- THEN the capsule MUST expose commands or artifact refs for coordination status, readiness,
  design-prep slices, and design-prep deferred packs
- AND those refs MUST remain machine-readable continuation anchors rather than long prompt text

#### Scenario: execution capsule carries promotion-readiness refs

- GIVEN the global execution capsule is emitted for agent continuation
- WHEN strict promotion readiness has not been proven in the current state
- THEN the capsule MUST include a bounded `promotion_readiness` ref with status, ready flag, blocker
  count, bounded blocker ids, required actions, and artifact graph entry count
- AND the capsule summary MUST expose the promotion-readiness status without embedding full command
  output
- AND deeper proof details MUST remain behind the promotion-readiness command ref

#### Scenario: execution capsule reports latest promotion-readiness proof freshness

- GIVEN a latest promotion-readiness proof artifact exists
- WHEN the global execution capsule is emitted
- THEN the capsule MUST include a bounded latest proof ref with proof artifact path, status,
  freshness reason, stage, recorded timestamp, verdict, and evidence refs
- AND a proof MUST be fresh only when schema, stage, primary root, promotion root, workspace HEAD,
  and dirty state match the current promotion-readiness payload
- AND the capsule MUST NOT execute checks or write artifacts while reading the proof ref

#### Scenario: execution capsule summarizes agentic iteration preflight

- GIVEN the global execution capsule is emitted for agent continuation
- WHEN the latest promotion-readiness proof is fresh, passed, and matches the current stage, primary
  root, promotion root, workspace HEAD, and dirty state
- AND the fail-closed promotion-readiness payload has no blocker other than
  `strict-readiness-checks-not-run`
- THEN the capsule MUST include a bounded `iteration_preflight` ref that reports strict-push
  readiness from the fresh proof
- AND the ref MUST expose host environment readiness, bounded non-blocking auxiliary environment
  issues, unresolved blocker ids, and the next action
- AND the capsule MUST NOT execute proof commands, mutate branches, mutate OpenSpec state, or write
  artifacts while producing the ref

#### Scenario: stale or blocked preflight remains blocked

- GIVEN the global execution capsule is emitted for agent continuation
- WHEN the latest promotion-readiness proof is stale, missing, failed, invalid, or does not match
  the current promotion-readiness payload
- OR the current fail-closed payload reports blockers beyond `strict-readiness-checks-not-run`
- THEN the `iteration_preflight` ref MUST remain blocked
- AND the next action MUST point to the bounded remediation or proof command rather than treating
  old evidence as current readiness

### Requirement: Human Gates Are Explicit And Sparse

Agentic surfaces MUST ask humans only at judgment, authority, destructive, security, public API,
budget, or incompatible-owner boundaries.

#### Scenario: nonblocking ambiguity becomes an assumption

- GIVEN an agent encounters a minor naming, layout, or tactic ambiguity
- WHEN the ambiguity does not change safe execution or user-facing acceptance
- THEN the agent SHOULD choose the local pattern and record an assumption
- AND it MUST NOT repeatedly ask the human for nonblocking preference details

#### Scenario: destructive or authority ambiguity asks before mutation

- GIVEN an agent plans destructive action, security-sensitive change, public API break, or
  incompatible subject ownership
- WHEN the ambiguity cannot be made safe by observe or dry-run behavior
- THEN the agent MUST ask for a human decision before mutation
- AND the decision MUST be recorded in the transition evidence or handoff packet

### Requirement: Execution Capsule Summary Lists Promotion Readiness Deep Ref

The global execution capsule summary MUST list promotion-readiness as a deep-context ref whenever
the capsule JSON carries a promotion-readiness command ref.

#### Scenario: summary exposes promotion-readiness continuation ref

- GIVEN `di-effect repo autonomy execution-capsule --output summary` is emitted
- AND the payload includes `deep_context_refs.promotion_readiness_command`
- WHEN an agent reads the compact `deep_refs` line
- THEN that line MUST include `promotion-readiness`
- AND the summary MUST still avoid embedding full readiness gate output

### Requirement: Agent Continuation Surfaces Expose Repair Posture

Agent continuation surfaces MUST expose compact repair posture for repeated local setup and strict
publication failures.

#### Scenario: continuation payloads name failure families

- GIVEN a promotion-readiness payload has failed strict-push precursor gates
- WHEN an agent reads the bounded continuation view
- THEN the view MUST expose the distinct failure families and first remediation action
- AND detailed command output MUST remain behind proof or command refs

#### Scenario: continuation payloads distinguish local setup posture

- GIVEN local artifact sinks or host environment surfaces are missing, stale, or auxiliary-drifted
- WHEN an agent reads the bounded continuation view
- THEN the view MUST distinguish blocking setup failures from advisory local setup work
- AND the next action MUST point to the smallest repo-owned bootstrap or proof command

#### Scenario: continuation payloads distinguish effective readiness from fail-closed payloads

- GIVEN the execution capsule reads a fail-closed promotion-readiness payload without running checks
- AND a latest promotion-readiness proof may be missing, stale, fresh-passed, or fresh-blocked
- WHEN the capsule projects the agent-facing continuation summary
- THEN it MUST expose a bounded effective readiness state that distinguishes `not-run`,
  `stale-proof`, `fresh-ready`, and `fresh-blocked`
- AND it MUST NOT describe a fresh passed proof as a failed proof merely because the read-only
  payload intentionally skipped checks

#### Scenario: continuation payloads expose one local setup posture

- GIVEN local setup surfaces include host env, local artifact sinks, proof sink, and report roots
- WHEN promotion-readiness or the execution capsule emits a bounded continuation view
- THEN the view MUST include blocking setup count, advisory setup count, and bounded repo-owned
  repair commands
- AND missing ignored local artifact directories MUST remain advisory until a corresponding gate
  fails

### Requirement: Execution Capsule Carries Tao Convergence

The global execution capsule MUST expose a bounded Tao convergence object so agents can continue
from anchor, coordinate, subject closure, gate graph, evidence, and residual posture without reading
full chat history.

#### Scenario: capsule exposes bounded Tao convergence

- GIVEN `di-effect repo autonomy execution-capsule --output json` is emitted
- WHEN the payload contains current coordination, readiness, design-prep, and promotion refs
- THEN it MUST also include a `tao_convergence` object with anchor, coordinate, subject closure,
  gate graph, Chronicle-first evidence, OpenSpec upgrade, and residual evolution summaries
- AND deeper facts MUST remain behind existing owner commands or proof refs

#### Scenario: capsule summary stays compact

- GIVEN `di-effect repo autonomy execution-capsule --output summary` is emitted
- WHEN the Tao convergence payload is present
- THEN the summary MUST include one compact convergence line
- AND it MUST NOT embed full transition pack manifests, proof logs, or design-prep path lists

#### Scenario: capsule keeps OpenSpec upgrade and post-LTS packs out of current-LTS mechanism claims

- GIVEN the current-LTS governance and capability rails are landed
- AND design-prep contains only deferred post-LTS entries
- WHEN the capsule reports Tao convergence and next action
- THEN current-LTS iteration mechanisms MUST NOT claim OpenSpec version upgrade, target backend
  execution, or deferred post-LTS pack implementation
- AND those residuals MUST remain visible as bounded deferred taxonomy coordinates or residuals

#### Scenario: capsule promotes terminal current-LTS posture into Python 3.12 epoch action

- GIVEN governance and capability current-LTS slices are landed
- AND design-prep has no current-LTS actionable entries
- AND design-prep still has deferred post-LTS entries
- WHEN the execution capsule is emitted
- THEN the capsule MUST include a bounded `python312_epoch` readiness projection
- AND the next action MUST point at opening or executing the governed Python 3.12 epoch transition
- AND the capsule MUST keep design-prep deferred entries visible as quarry evidence rather than
  claiming current-LTS support

### Requirement: Post-LTS Transition Pack Selection Is Machine-Readable

The global agent continuation surfaces MUST select one deterministic post-LTS design-prep pack
candidate while preserving deferred status, prerequisites, and evidence refs as bounded
machine-readable fields.

#### Scenario: deferred pack ledger ranks transition candidates

- GIVEN design-prep contains only deferred post-LTS entries
- WHEN the deferred pack ledger groups retained paths
- THEN each pack row MUST include a deterministic transition rank, transition candidate id,
  suggested task branch, prerequisites, and evidence refs
- AND exactly one available pack MUST be exposed as the recommended transition candidate
- AND the ledger MUST NOT claim current-LTS support or mutate the retained design-prep worktree

#### Scenario: execution capsule selects the recommended post-LTS pack

- GIVEN governance and capability current-LTS slices have landed
- AND design-prep has no current-LTS actionable entries
- AND the deferred pack ledger exposes a recommended transition candidate
- WHEN the global execution capsule selects the next action
- THEN `next_action.kind` MUST identify a governed Python 3.12 epoch transition
- AND the next action MUST include the selected pack id, transition candidate id, suggested task
  branch, prerequisites, and evidence refs
- AND the capsule summary MUST stay compact without embedding retained design-prep history

#### Scenario: Python 3.12 epoch readiness carries the same candidate

- GIVEN Python 3.12 epoch readiness consumes the deferred pack ledger
- WHEN deferred post-LTS packs remain
- THEN epoch readiness MUST expose the same recommended pack id, transition candidate id, and
  suggested task branch
- AND it MUST keep provider execution, target backend execution, and Rust hot-path runtime support
  deferred until owner proof lanes close

### Requirement: Empty Design-Prep Terminal Queue Selects Epoch Switch

The global execution capsule MUST distinguish an empty retained current-LTS design-prep terminal
queue from an unknown design-prep state.

#### Scenario: empty terminal queue selects Python 3.12 epoch switch

- GIVEN governance and capability current-LTS readiness slices have landed
- AND the retained design-prep terminal slice queue has zero current-LTS actionable entries
- AND the retained design-prep terminal slice queue has zero total entries
- AND the design-prep deferred pack ledger has zero deferred entries
- WHEN `di-effect repo autonomy execution-capsule --output json` is emitted
- THEN the capsule MUST set `design_prep.current_lts_terminal` to `true`
- AND it MUST set `next_action.kind` to `switch-python312-epoch`
- AND it MUST NOT fall back to a generic inspect action
- AND it MUST keep `requires_human=false` and `autocontinue_allowed=true`

#### Scenario: deferred packs still select transition pack

- GIVEN governance and capability current-LTS readiness slices have landed
- AND the retained design-prep terminal slice queue has zero current-LTS actionable entries
- AND deferred post-LTS packs remain
- WHEN the execution capsule is emitted
- THEN the capsule MUST keep selecting `open-python312-epoch-transition`
- AND it MUST expose the selected deferred pack and evidence refs as bounded machine-readable fields

### Requirement: Capsule Advances Past Completed Python 3.12 Epoch Switch

The global execution capsule MUST NOT keep selecting the Python 3.12 switch once the epoch readiness
payload is active and design-prep deferred evidence is empty.

#### Scenario: active epoch selects post-LTS target topology continuation

- GIVEN governance and capability readiness slices have landed
- AND design-prep current-LTS and deferred queues are empty
- AND Python 3.12 epoch readiness reports `active`
- WHEN the global execution capsule selects the next action
- THEN the next action MUST be `open-post-lts-target-topology`
- AND it MUST preserve Rust hot-path runtime, provider execution, and target backend support as
  future governed work until code and proof exist

### Requirement: Python 3.12 Capsule Projection Is Type-Checkable

Python 3.12 execution-capsule refs MUST remain bounded mapping projections that pass the repository
static type gates.

#### Scenario: mapping normalization is explicit

- GIVEN the execution capsule projects a Python 3.12 readiness payload
- WHEN nested payload values are normalized into bounded mapping refs
- THEN the projection helper MUST expose type-checkable `Mapping[str, object]` values
- AND strict publication type gates MUST NOT need to infer unchecked mapping key/value types

### Requirement: Execution Capsule Projects Post-LTS Target Topology Boundary

The global execution capsule MUST expose a bounded post-LTS target topology boundary ref after the
Python 3.12 epoch is active and design-prep queues are closed.

#### Scenario: capsule next action cites structured topology blockers

- GIVEN the Python 3.12 epoch is active
- AND current-LTS design-prep queues are closed
- AND no deferred design-prep pack is selected
- WHEN the execution capsule is emitted
- THEN the capsule MUST include a `post_lts_target_topology` ref
- AND the next action MUST cite the target topology boundary authority and blocker refs
- AND the capsule MUST NOT claim provider execution, target backend execution, or Rust hot-path
  runtime support

#### Scenario: capsule summary remains compact

- GIVEN the execution capsule includes post-LTS target topology status
- WHEN summary output is emitted
- THEN it MUST include one bounded target-topology line
- AND deep refs MUST point agents to coordination, readiness, capability, design-prep, Python 3.12,
  promotion-readiness, and target-topology evidence

### Requirement: Subject-Owned Skill Portfolio Contract

Tracked repository skills MUST be governed by one machine-readable subject-owned activation contract
that declares each active skill's subject, operation, authority, lifecycle, composition edges, and
compatibility aliases for retired skill names.

#### Scenario: active subject has one primary owner

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` uses contract version 2
- WHEN skill activation contracts are validated
- THEN each active skill row MUST declare `subject`, `operation`, `authority`, and `lifecycle`
- AND each non-retired `subject` MUST have no more than one `authority = "primary"` owner
- AND invalid authority or lifecycle values MUST emit deterministic contract issues

#### Scenario: action skills declare their parent owner

- GIVEN a skill row declares `authority = "action"`
- WHEN the activation contract is validated
- THEN it MUST declare `supports` for at least one primary skill
- AND each `supports`, `may_coactivate`, or `excludes` target MUST reference a known skill row

#### Scenario: overlapping activation coverage is explicit

- GIVEN two skill rows match the same tracked repository path
- WHEN full skill activation closure is validated
- THEN the pair MUST be connected by `may_coactivate`, `supports`, or `excludes`
- AND an undeclared overlap MUST emit an `overlap_contract` issue naming the skill pair and path

#### Scenario: retired skill names are denied on active surfaces

- GIVEN version 2 contract metadata declares retired skill names
- WHEN active agent, docs, rules, or skill surfaces are scanned
- THEN retired skill names MUST NOT appear as current active skill identities
- AND residue MUST emit a `retired_skill_name_residue` issue

#### Scenario: skill evidence parser paths stay portfolio-owned

- GIVEN a tracked implementation path under
  `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/`
- WHEN skill activation is resolved for that path
- THEN `di-effect-skill-portfolio-governance` MUST activate as the semantic owner
- AND `di-effect-code-change-implementation` MAY activate only as package-editing support

#### Scenario: remote CI runtime residual evidence routes to parity owner

- GIVEN retained remote CI evidence records a hosted job failure with a dependency-fetch,
  package-install, network-timeout, OpenSpec MCP smoke timeout, or runner-resource-pressure category
- WHEN skill opportunity evidence mining reads the structured remote CI JSONL evidence
- THEN it MUST route the unresolved residual to `di-effect-ci-runtime-parity-diagnosis`
- AND it MUST preserve provider, pipeline id, job id/name, ref, SHA, dependency source, failure
  pattern, smoke phase or timeout posture, retry posture, and recovery action when those fields are
  present
- AND a later clean parseable remote CI observation MUST close that live opportunity only when it
  matches the residual by provider plus job, pipeline, run, workflow run, or SHA/ref identity
- AND an unrelated later clean remote CI observation MUST NOT close the live opportunity

#### Scenario: remote CI residual capture records GitLab dependency evidence

- GIVEN a hosted GitLab pipeline has a failed job whose trace contains a bounded dependency-fetch
  failure pattern such as pip `IncompleteRead`
- WHEN `di-effect ci evidence gitlab-pipelines --include-jobs --include-failed-job-traces` captures
  that pipeline
- THEN the command MUST append a `remote_ci_job_observation` row under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the row MUST include provider, pipeline id, job id/name, ref, SHA, status, failure category,
  dependency source, failure pattern, retry posture, recovery action, and compact log excerpt when
  those facts are available
- AND `di-effect repo opportunity skill-scan` MUST route the unresolved job residual to
  `di-effect-ci-runtime-parity-diagnosis`
- AND the capture command MUST NOT cancel, retry, create, or otherwise mutate remote pipelines or
  jobs

#### Scenario: skill opportunity history remains bounded

- GIVEN `di-effect repo opportunity skill-scan` writes a timestamped opportunity history snapshot
- WHEN it writes a new `opportunities_*.json` snapshot
- THEN it MUST retain only the bounded recent same-stem opportunity snapshot window
- AND it MUST NOT delete other history stems or unrelated runtime evidence

#### Scenario: historical skill evidence reads bounded snapshots

- GIVEN retained skill opportunity history snapshots exist under `var/artifacts/skills/history/`
- WHEN `di-effect repo opportunity skill-scan` mines historical skill evidence
- THEN it MUST read only the bounded recent opportunity snapshot window
- AND older snapshots outside that window MUST NOT create current live opportunities

### Requirement: Skill Proof Covers Composition And Conflict Cases

`skill-proof` MUST compare activation-contract skill relations with proof cases that exercise those
relations. Declared `supports` and `excludes` relations MUST require proof. Declared
`may_coactivate` relations SHOULD require proof when recommendation signals show high-risk
interaction, including overlapping activation path globs. Relation proof acceptance MUST name the
boundary it proves so proof rows are not merely descriptive relation metadata.

#### Scenario: composition cases name primary and supporting skills

- GIVEN `.config/tooling/repo/skill_proofs.toml` includes a proof suite with a
  `composition_activation` case
- WHEN skill-scan or skill-proof validates the proof suite
- THEN the case MUST declare `expected_primary_skill`
- AND it MUST declare at least one `expected_supporting_skills` entry
- AND referenced skills MUST resolve to known tracked skills

#### Scenario: conflict cases name the selected primary skill

- GIVEN `.config/tooling/repo/skill_proofs.toml` includes a proof suite with a `conflict_resolution`
  case
- WHEN skill-scan or skill-proof validates the proof suite
- THEN the case MUST declare `expected_primary_skill`
- AND referenced skills MUST resolve to known tracked skills

#### Scenario: relation proof cases stay primary-owned

- GIVEN `.config/tooling/repo/skill_proofs.toml` includes a `composition_activation` or
  `conflict_resolution` case
- WHEN skill-scan or skill-proof validates the proof suite
- THEN the case SHOULD live in the suite named by `expected_primary_skill`
- AND a mismatch SHOULD emit a deterministic warning or opportunity without changing activation
  contract relation authority

#### Scenario: relation proof acceptance names the boundary

- GIVEN `.config/tooling/repo/skill_proofs.toml` includes a `composition_activation` or
  `conflict_resolution` case with acceptance statements
- WHEN skill-scan or skill-proof validates the proof suite
- THEN composition acceptance MUST identify the primary authority and supporting/helper boundary
- AND conflict acceptance MUST identify the primary authority and conflict, forbidden, or exclusion
  boundary
- AND weak relation acceptance MUST be reported as a fail-level proof finding before closeout

#### Scenario: CI runtime code-fix relation proofs stay parity-owned

- GIVEN `di-effect-ci-runtime-parity-diagnosis` declares coactivation with
  `di-effect-code-change-implementation` for hosted, remote, or emulator bootstrap drift that
  requires package or test edits
- WHEN `.config/tooling/repo/skill_proofs.toml` proves a CI runtime parity update that diagnoses
  runner divergence and repairs shared bootstrap or transport code
- THEN the composition case MUST be owned by the `di-effect-ci-runtime-parity-diagnosis` suite
- AND `expected_primary_skill` MUST remain `di-effect-ci-runtime-parity-diagnosis`
- AND `di-effect-code-change-implementation` MUST appear only as a supporting skill for package or
  test implementation work

#### Scenario: workspace guide relation proofs stay bootstrap-owned

- GIVEN `di-effect-agent-workspace-bootstrap` declares coactivation with
  `di-effect-knowledge-surface-governance` for tracked agentic workspace guide updates
- WHEN `.config/tooling/repo/skill_proofs.toml` proves an agent workspace bootstrap update that also
  refreshes `docs/operations/agentic-workspace.md`
- THEN the composition case MUST be owned by the `di-effect-agent-workspace-bootstrap` suite
- AND `expected_primary_skill` MUST remain `di-effect-agent-workspace-bootstrap`
- AND `di-effect-knowledge-surface-governance` MUST appear only as a supporting skill for governed
  documentation obligations

#### Scenario: OpenSpec DEC relation proofs stay governance-owned

- GIVEN `di-effect-openspec-governance` declares coactivation with
  `di-effect-knowledge-surface-governance` for accepted OpenSpec governance DEC updates
- WHEN `.config/tooling/repo/skill_proofs.toml` proves an OpenSpec governance proposal that also
  refreshes `docs/decisions/dec/accepted/dec-001-open-spec-governance.md`
- THEN the composition case MUST be owned by the `di-effect-openspec-governance` suite
- AND `expected_primary_skill` MUST remain `di-effect-openspec-governance`
- AND `di-effect-knowledge-surface-governance` MUST appear only as a supporting skill for governed
  DEC metadata and documentation obligations

#### Scenario: local-reproduced CI gate failures stay quality-owned

- GIVEN `di-effect-quality-gate-triage` declares coactivation with
  `di-effect-ci-runtime-parity-diagnosis`
- WHEN `.config/tooling/repo/skill_proofs.toml` proves a conflict where a hosted CI failure
  reproduces locally with the same gate error and no runner, cache, artifact, interpreter, or
  checkout drift
- THEN the conflict-resolution case MUST be owned by the `di-effect-quality-gate-triage` suite
- AND `expected_primary_skill` MUST remain `di-effect-quality-gate-triage`
- AND `di-effect-ci-runtime-parity-diagnosis` MUST be named as the forbidden non-owner for that
  identical local and remote gate failure

#### Scenario: repo infrastructure code relation proofs stay baseline-owned

- GIVEN `di-effect-repo-infrastructure-governance` declares coactivation with
  `di-effect-code-change-implementation` for repo baseline enforcement implementation under package
  or test paths
- WHEN `.config/tooling/repo/skill_proofs.toml` proves a repo baseline rule update implemented
  through module-layout, governed-Python, policy-front-door, or focused test code
- THEN the composition case MUST be owned by the `di-effect-repo-infrastructure-governance` suite
- AND `expected_primary_skill` MUST remain `di-effect-repo-infrastructure-governance`
- AND `di-effect-code-change-implementation` MUST appear only as a supporting skill for package and
  test implementation discipline

#### Scenario: workspace control-plane relation proofs stay bootstrap-owned

- GIVEN `di-effect-agent-workspace-bootstrap` declares coactivation with
  `di-effect-control-plane-task-coordination` for workspace readiness that must verify or consume
  control-plane sync-state
- WHEN `.config/tooling/repo/skill_proofs.toml` proves a workspace bootstrap update that also checks
  control-plane readiness, peer-state routing, or sync-state evidence
- THEN the composition case MUST be owned by the `di-effect-agent-workspace-bootstrap` suite
- AND `expected_primary_skill` MUST remain `di-effect-agent-workspace-bootstrap`
- AND `di-effect-control-plane-task-coordination` MUST appear only as a supporting skill for
  coordination readiness rather than replacing the workspace bootstrap owner

#### Scenario: control-plane infrastructure relation proofs stay coordination-owned

- GIVEN `di-effect-control-plane-task-coordination` declares coactivation with
  `di-effect-repo-infrastructure-governance` for control-plane task-state, lease, sync-state, or
  commit-guardrail mechanism work that also touches tracked repo configuration
- WHEN `.config/tooling/repo/skill_proofs.toml` proves a control-plane mechanism update that also
  requires repo baseline or `.config/` governance evidence
- THEN the composition case MUST be owned by the `di-effect-control-plane-task-coordination` suite
- AND `expected_primary_skill` MUST remain `di-effect-control-plane-task-coordination`
- AND `di-effect-repo-infrastructure-governance` MUST appear only as a supporting skill for
  baseline/config governance rather than replacing the control-plane coordination owner

#### Scenario: relation coverage accepts only passing proof cases

- GIVEN `.config/tooling/repo/skill_proofs.toml` includes a `composition_activation` or
  `conflict_resolution` case that names relation participants
- WHEN skill-proof builds activation-contract-derived relation coverage
- THEN the relation MUST be marked covered only if the proof case passes static proof validation
- AND a warning or failing proof case MUST NOT satisfy required, recommended, or optional relation
  coverage
- AND the report MUST keep the case finding visible while leaving the declared relation uncovered
  until valid proof evidence exists

#### Scenario: overlapping activation paths recommend relation proof

- GIVEN two active skills declare a `may_coactivate` relation
- AND both skill contracts contain activation `path_globs`
- AND at least one source path glob overlaps at a segment boundary with at least one target path
  glob
- WHEN `di-effect repo opportunity skill-proof` builds relation coverage
- THEN the relation row MUST include `overlapping_activation_paths` in `recommendation_reasons`
- AND an uncovered relation with that reason MUST emit a `proof_relation_recommended` finding

#### Scenario: covered overlapping relation stays clean

- GIVEN two active skills declare a `may_coactivate` relation with overlapping activation
  `path_globs`
- AND a valid `composition_activation` proof case names one side as `expected_primary_skill` and the
  other side as an `expected_supporting_skills` entry
- WHEN `di-effect repo opportunity skill-proof --check --fail-on-findings` runs
- THEN the relation MUST be reported as covered
- AND it MUST NOT emit a relation finding for that overlap

#### Scenario: knowledge project-surface relation proofs stay knowledge-owned

- GIVEN `di-effect-knowledge-surface-governance` declares coactivation with
  `di-effect-repo-infrastructure-governance` for root project-presentation work that mixes governed
  repository-facing prose with root or project-surface mechanics
- WHEN `.config/tooling/repo/skill_proofs.toml` proves updates to README, CHANGELOG, CONTRIBUTING,
  license, or GitLab project-facing guidance that also require repository baseline or root-surface
  validation evidence
- THEN the composition case MUST be owned by the `di-effect-knowledge-surface-governance` suite
- AND `expected_primary_skill` MUST remain `di-effect-knowledge-surface-governance`
- AND `di-effect-repo-infrastructure-governance` MUST appear only as a supporting skill for
  repository surface mechanics rather than replacing the knowledge-surface owner

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
projection freshness posture, activation-contract-derived relation proof coverage, and
existing-skill residuals from approved structured evidence while preserving tracked skill structure,
activation coverage, and proof ledgers as the SSOT, separating structural drift from coverage-gap
candidates, and excluding generated policy governance-fact artifacts from evidence inputs.

#### Scenario: unknown skill invocation becomes a candidate row

- GIVEN retained evidence mentions an unknown `$di-effect-*` or `$openspec-*` skill token or an
  explicit `missing skill: <name>` marker
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include an `unmapped_skill_invocation` row with category `evidence_new_skill`
- AND the row MUST preserve evidence source paths and source count

#### Scenario: generic shell variables are not skill candidates

- GIVEN retained evidence contains lowercase shell or template variables such as `$path`,
  `$provider`, or `$branch`
- AND the evidence does not include an explicit missing-skill marker for those names
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST NOT emit `unmapped_skill_invocation` rows for those generic `$token` values
- AND unknown `$token` invocations MUST count as new-skill evidence only when they use the
  `$di-effect-*` or `$openspec-*` skill namespaces

#### Scenario: repeated uncovered path evidence becomes a coverage-gap row

- GIVEN two or more retained evidence sources mention the same repository path
- AND that path does not match any tracked skill activation contract row
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include an `uncovered_path_evidence` row with category
  `evidence_contract_gap`
- AND the row MUST preserve evidence source paths and source count

#### Scenario: activation contracts remain the coverage authority

- GIVEN retained evidence mentions a repository path
- AND `.config/tooling/repo/skill_activation_contracts.toml` maps that path to one or more skills
- WHEN evidence mining evaluates the path
- THEN the scanner MUST NOT emit an uncovered-path row for that path
- AND it MUST reuse the canonical activation matching logic instead of duplicating path-glob rules

#### Scenario: live skill opportunity output is not recursive input

- GIVEN `di-effect repo opportunity skill-scan` writes `var/artifacts/skills/opportunities.json` or
  `var/artifacts/skills/opportunities.md`
- WHEN a later scan mines evidence inputs
- THEN it MUST NOT use those live output files as evidence for new rows
- AND historical snapshots may be read only from the governed skill-opportunity history location

#### Scenario: meta-skill evidence stays second-order

- GIVEN retained evidence mentions an explicit `meta skill: <name>` marker or a bounded second-order
  skill-system concern
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include a `meta_skill_evidence` row with category `evidence_meta_skill`
- AND the row MUST preserve the meta-skill family or explicit candidate name
- AND ordinary domain skill evidence MUST continue to use `evidence_new_skill`

#### Scenario: meta-skill taxonomy remains bounded

- GIVEN evidence mining classifies second-order skill-system concerns
- WHEN it chooses a meta-skill family
- THEN it MUST classify the signal as composition, evaluation, lifecycle, representation, or safety
- AND it MUST NOT create an open-ended unreviewed meta-skill category

#### Scenario: external skill adoption requires provenance boundary

- GIVEN tracked `SKILL.md` guidance mentions external or third-party skill sources, skill
  marketplaces, installable skills, GitHub repo paths, or `$CODEX_HOME/skills`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST require the same skill guidance to name provenance, trusted-source review,
  pinned revision, approval, checksum, or allowlist boundaries
- AND missing trust-boundary guidance MUST emit an `external_skill_without_trust_boundary` row
- AND the row MUST remain a structural tracked-skill opportunity rather than an evidence-backed
  meta-skill candidate

#### Scenario: skill interface metadata sidecar stays canonical

- GIVEN a tracked skill publishes `skills/<skill>/agents/interface.yaml`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST require `skills/<skill>/agents/interface.yaml.meta.toml`
- AND the sidecar `schema_ref` MUST be `resources/schema/docos/skill-interface.schema.json`
- AND missing or mismatched sidecars MUST emit deterministic structural opportunity rows
- AND this sidecar scan MUST NOT replace the broader DocOS machine-document registry checks

#### Scenario: present skill proof suites are validated

- GIVEN `.config/tooling/repo/skill_proofs.toml` publishes a suite keyed by a tracked skill
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST validate the ledger version, owning suite key, and cases
- AND invalid proof suites MUST emit deterministic opportunity rows
- AND proof validation MUST NOT replace `skills/<skill>/agents/interface.yaml` or activation
  coverage contracts

#### Scenario: proof-strength opportunities are structural

- GIVEN a relation proof case has a primary-suite mismatch or weak relation-boundary acceptance
- WHEN `di-effect repo opportunity skill-scan` builds structural opportunities
- THEN it MUST emit deterministic proof-case opportunity rows
- AND those rows MUST remain structural skill portfolio opportunities rather than evidence-backed
  new-skill candidates

#### Scenario: skill proof suites require lifecycle case coverage

- GIVEN `.config/tooling/repo/skill_proofs.toml` publishes a suite keyed by a tracked skill
- WHEN `di-effect repo opportunity skill-scan` or `di-effect repo opportunity skill-proof` validates
  the suite
- THEN the suite MUST include `positive_activation`, `negative_activation`, `boundary_activation`,
  and `closure_validation` case kinds
- AND missing required case kinds MUST emit deterministic opportunity rows or failing proof findings
  that name the missing kinds
- AND the required case-kind list MUST be shared by the scanner and proof report builder

#### Scenario: legacy per-skill eval files are rejected

- GIVEN a tracked skill contains `skills/<skill>/eval.yaml`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST emit a `legacy_skill_eval_yaml` row naming the legacy file
- AND `di-effect repo opportunity skill-proof` MUST treat `.config/tooling/repo/skill_proofs.toml`
  as the only skill proof source

#### Scenario: meta-skill guidance requires skill proof

- GIVEN active `SKILL.md` guidance discusses meta skills, skill evaluation, trigger accuracy,
  negative controls, or forward tests
- WHEN the skill lacks a suite in `.config/tooling/repo/skill_proofs.toml`
- THEN `di-effect repo opportunity skill-scan` MUST emit a `missing_skill_proof_suite` row
- AND the row MUST stay in the structural skill portfolio category rather than evidence-backed
  new-skill or contract-gap categories

#### Scenario: skill proof runner emits deterministic artifacts

- GIVEN `.config/tooling/repo/skill_proofs.toml` includes one or more proof suites
- WHEN `di-effect repo opportunity skill-proof` builds its report
- THEN it MUST emit JSON and Markdown artifacts under the canonical skill artifact root
- AND the report MUST summarize suite count, case count, pass count, warning count, failure count,
  and findings
- AND closeout gate mode MUST exit non-zero when failing proof findings remain

#### Scenario: activation contract findings become portfolio opportunities

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` has validation issues
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN each skill activation contract issue MUST be projected as a `portfolio_contract` opportunity
- AND the projected row MUST preserve the validation issue key, evidence message, and policy path

#### Scenario: skill proof runner summarizes composition posture

- GIVEN one or more proof suites include `composition_activation` or `conflict_resolution` cases
- WHEN `di-effect repo opportunity skill-proof` builds its report
- THEN the summary MUST include composition case count, passing composition case count, and
  conflict-resolution case count
- AND activation-contract primary-owner conflicts and retired-name residue counts MUST be visible in
  the summary when those findings exist

#### Scenario: skill proof runner validates references without execution

- GIVEN a proof case declares expected skills, forbidden skills, expected pre-reads, or validation
  commands
- WHEN `di-effect repo opportunity skill-proof` evaluates the case
- THEN it MUST verify referenced skills and pre-read paths against tracked repository state
- AND it MUST resolve validation commands against the public command plane
- AND it MUST NOT execute prompt text or arbitrary validation commands

#### Scenario: skill proof runner classifies portfolio coverage

- GIVEN tracked skills exist with or without suites in `.config/tooling/repo/skill_proofs.toml`
- WHEN `di-effect repo opportunity skill-proof` builds its report
- THEN it MUST emit a coverage row for each tracked skill
- AND each row MUST classify the skill as covered, required, recommended, or optional
- AND coverage classification MUST derive high-impact recommendations from tracked activation
  contracts instead of a parallel routing registry

#### Scenario: recommended coverage stays warning-only

- GIVEN a skill lacks a skill proof suite
- AND its activation contract shows high-impact governed scope
- WHEN `di-effect repo opportunity skill-proof --fail-on-findings` runs
- THEN the missing coverage SHOULD be reported as a warning finding
- AND the command MUST NOT exit non-zero unless failing findings remain

#### Scenario: proof coverage findings become local task rows

- GIVEN `di-effect repo opportunity skill-proof` has emitted coverage findings in
  `var/artifacts/skills/proof_report.json`
- WHEN `di-effect repo opportunity skill-proof-sync --apply` runs
- THEN it MUST write `var/artifacts/skills/proof_tasks.json`
- AND each task MUST preserve the source finding id, skill, coverage status, severity, evidence, and
  coverage reasons
- AND it MUST project only `proof_coverage_required` and `proof_coverage_recommended` findings

#### Scenario: proof coverage sync preserves source authority boundaries

- GIVEN structural skill opportunities are stored in `var/artifacts/skills/opportunities.json`
- AND proof coverage posture is stored in `var/artifacts/skills/proof_report.json`
- WHEN task projection commands run
- THEN `di-effect repo opportunity skill-sync` MUST continue to project structural opportunity rows
- AND `di-effect repo opportunity skill-proof-sync` MUST continue to project proof coverage backlog
  rows
- AND neither command MUST duplicate coverage classification rules from activation contracts

#### Scenario: runtime evidence paths do not become coverage gaps

- GIVEN retained evidence text mentions repeated `var/**` runtime artifact paths
- WHEN `di-effect repo opportunity skill-scan` builds uncovered path evidence rows
- THEN it MUST NOT emit `uncovered_path_evidence` rows for those runtime paths
- AND it MUST still read approved retained evidence files as evidence sources

#### Scenario: shared OpenSpec action skills prove lifecycle boundaries

- GIVEN the tracked shared `openspec-*` action skills define adjacent lifecycle actions
- WHEN they publish suites in `.config/tooling/repo/skill_proofs.toml`
- THEN `di-effect repo opportunity skill-proof` MUST validate their positive, negative, boundary,
  and closure cases
- AND the proof suites MUST preserve the shared skill bodies as the agent-facing workflow source

#### Scenario: skill-scan exposes activation-contract coverage matrix

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` declares tracked skills and required
  repository scope
- WHEN `di-effect repo opportunity skill-scan` builds its JSON report
- THEN the report MUST include a `coverage_matrix` object
- AND the matrix MUST include summary counts, per-skill subject/authority/operation rows, and
  required-scope rows
- AND required-scope coverage MUST be derived from the canonical activation matching logic or
  activation-contract path-glob rows rather than a parallel registry

#### Scenario: skill-scan Markdown renders coverage posture

- GIVEN `di-effect repo opportunity skill-scan` builds its Markdown report
- WHEN the report includes a `coverage_matrix` object
- THEN the Markdown MUST render `Coverage Matrix` and `Required Scope` sections
- AND those sections MUST be rendered from the JSON matrix payload rather than a separate
  Markdown-only computation

#### Scenario: skill proof reports relation coverage

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` declares `may_coactivate`,
  `supports`, or `excludes` relations
- WHEN `di-effect repo opportunity skill-proof` builds its JSON report
- THEN the report MUST include `relation_coverage` rows derived from activation-contract relations
- AND the summary MUST include declared, covered, uncovered, required, and required-uncovered
  relation counts
- AND relation coverage MUST NOT replace activation-contract relation validation

#### Scenario: required relation gaps are actionable without blocking warning-only proof reports

- GIVEN a declared `supports` or `excludes` relation has no matching composition or conflict proof
  case
- WHEN `di-effect repo opportunity skill-proof` builds its report
- THEN the report MUST emit a warning finding with check `proof_relation_uncovered`
- AND `di-effect repo opportunity skill-proof --fail-on-findings` MUST continue to fail only when
  failing findings remain
- AND `di-effect repo opportunity skill-proof-sync` MUST project the warning into a local task row
  that preserves the source skill, relation kind, target skill, and source finding id

#### Scenario: relation coverage includes proof priority

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` declares `may_coactivate`,
  `supports`, or `excludes` relations
- WHEN `di-effect repo opportunity skill-proof` builds its JSON report
- THEN each `relation_coverage` row MUST include proof priority
- AND `supports` and `excludes` relations MUST be classified as required
- AND `may_coactivate` relations MUST be classified as optional unless activation-contract fields
  derive a high-risk recommendation

#### Scenario: high-risk coactivation recommendations stay warning-only

- GIVEN a declared `may_coactivate` relation has no matching composition proof case
- AND both endpoints share coordination or guard broadcast, high validation blast radius, and
  governance path scope in activation contracts
- WHEN `di-effect repo opportunity skill-proof` builds its report
- THEN the report MUST emit a warning finding with check `proof_relation_recommended`
- AND `di-effect repo opportunity skill-proof --fail-on-findings` MUST continue to fail only when
  failing findings remain
- AND `di-effect repo opportunity skill-proof-sync` MUST project the warning into a local task row
  that preserves relation priority and recommendation reasons

#### Scenario: recommended coactivation gaps can close through primary-owned composition cases

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` derives high-risk recommended
  `may_coactivate` relation proof gaps
- WHEN `.config/tooling/repo/skill_proofs.toml` adds composition cases owned by the expected primary
  skill suites
- THEN `di-effect repo opportunity skill-proof` MUST count those relation rows as covered
- AND recommended relation gaps SHOULD be zero when every high-risk pair has such a case

#### Scenario: OpenSpec action support relations are covered by parent composition proofs

- GIVEN the shared `openspec-change-explore`, `openspec-change-propose`, `openspec-change-apply`,
  and `openspec-change-archive` skills declare `supports = ["di-effect-openspec-governance"]`
- WHEN `di-effect repo opportunity skill-proof` builds relation coverage
- THEN each support relation MUST be covered by a composition case owned by
  `di-effect-openspec-governance`
- AND required relation gaps MUST be zero for those shared OpenSpec action skills

#### Scenario: routing near-miss and decay evidence remain bounded meta signals

- GIVEN retained evidence mentions wrong-skill triggers, activation misses, routing corrections,
  stale skills, reference drift, command drift, or skill decay
- WHEN `di-effect repo opportunity skill-scan` mines evidence
- THEN routing near-miss signals MUST map to the `evaluate` meta-skill family
- AND skill decay or drift signals MUST map to the `lifecycle` meta-skill family
- AND emitted meta-skill evidence rows MUST name `di-effect-skill-portfolio-governance` as their
  owning skill rather than presenting the meta family as a candidate skill name
- AND the scanner MUST NOT create open-ended meta-skill families for those phrasing variants

#### Scenario: operating-language skill evidence maps to stable taxonomy

- GIVEN retained evidence uses English or Chinese markers for unknown skills, meta-skill candidates,
  routing misses, trigger errors, lifecycle drift, representation gaps, or safety concerns
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST classify those signals into the same stable opportunity categories used for
  English evidence
- AND Chinese evidence MUST NOT create language-specific opportunity categories or skill families
- AND explicit meta-skill markers MUST be excluded from ordinary unknown-skill candidate rows

#### Scenario: Chinese meta-skill signals remain bounded

- GIVEN retained Chinese evidence mentions skill composition, evaluation, lifecycle, representation,
  or safety concerns
- WHEN evidence mining classifies the meta-skill signal
- THEN it MUST map the signal to one of `compose`, `evaluate`, `lifecycle`, `represent`, or `safety`
- AND it MUST preserve explicit candidate names separately from those bounded families

#### Scenario: skill portfolio OpenSpec lifecycle relations stay primary-owned

- GIVEN `di-effect-skill-portfolio-governance` declares coactivation with
  `di-effect-openspec-governance` and shared `openspec-change-*` action skills
- WHEN `.config/tooling/repo/skill_proofs.toml` proves a skill portfolio change that uses OpenSpec
  explore, propose, apply, or archive lifecycle helpers
- THEN the composition case MUST be owned by the `di-effect-skill-portfolio-governance` suite
- AND `expected_primary_skill` MUST remain `di-effect-skill-portfolio-governance`
- AND OpenSpec governance or `openspec-change-*` skills MUST appear only as supporting skills for
  that skill portfolio proof

#### Scenario: skill portfolio scanner implementation relations stay primary-owned

- GIVEN `di-effect-skill-portfolio-governance` declares coactivation with
  `di-effect-code-change-implementation` for skill scanner, proof runtime, or skill opportunity
  tests
- WHEN `.config/tooling/repo/skill_proofs.toml` proves a skill portfolio update that changes
  scanner/runtime evidence handling or targeted skill opportunity tests
- THEN the composition case MUST be owned by the `di-effect-skill-portfolio-governance` suite
- AND `expected_primary_skill` MUST remain `di-effect-skill-portfolio-governance`
- AND `di-effect-code-change-implementation` MUST appear only as a supporting skill for package or
  test implementation work

#### Scenario: skill discovery gap evidence stays evaluative

- GIVEN retained evidence says new skill discovery, skill opportunity discovery, or skill
  self-discovery has a gap
- AND the evidence does not name an explicit missing skill candidate
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include a `meta_skill_evidence` row with category `evidence_meta_skill`
- AND the row MUST classify the signal as the bounded `evaluate` meta-skill family
- AND the row MUST name `di-effect-skill-portfolio-governance` as `skill`
- AND the scanner MUST NOT infer an ordinary `evidence_new_skill` candidate from the generic
  discovery-gap phrasing

#### Scenario: generated policy evidence is not mined as skill evidence

- GIVEN `di-effect policy run` writes generated governance facts, manifests, or policy logs under
  `var/evidence/**`
- AND those generated artifacts contain skill-proof, skill-opportunity, or skill-discovery command
  text copied from activation obligations or changed files
- WHEN `di-effect repo opportunity skill-scan` mines retained evidence
- THEN the scanner MUST NOT use those generated policy artifacts as evidence sources
- AND it MUST NOT emit meta-skill or new-skill candidate rows from generated policy artifact text

#### Scenario: skill-scan writes retained history snapshots

- GIVEN `di-effect repo opportunity skill-scan` writes `var/artifacts/skills/opportunities.json` and
  `var/artifacts/skills/opportunities.md`
- WHEN the command runs without `--check`
- THEN it MUST also write one timestamped JSON snapshot under `var/artifacts/skills/history/`
- AND the snapshot payload MUST match the generated skill-opportunity report payload
- AND `di-effect repo opportunity skill-scan --check` MUST NOT create or update history snapshots

#### Scenario: explicit skill shorthand resolves to canonical names

- GIVEN retained evidence uses an explicit missing-skill marker with a bare skill shorthand
- AND the tracked portfolio already contains a namespaced skill matching that shorthand
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST resolve the evidence to the existing canonical skill name before deciding
  whether it is unknown
- AND it MUST NOT emit a new-skill candidate for an existing canonical skill

#### Scenario: bare repo skill candidates use the repository namespace

- GIVEN retained evidence uses an explicit missing-skill marker with a bare unknown skill name
- AND the active tracked portfolio uses namespaced repository skills without bare active skill names
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST emit the candidate under the repository `di-effect-*` namespace
- AND namespaced `$di-effect-*` or `$openspec-*` evidence MUST remain unchanged

#### Scenario: subject-first skill-gap markers become candidate rows

- GIVEN retained evidence uses a subject-first explicit skill-gap marker such as
  `skill gap: <name>`, `skill needed: <name>`, or `技能缺口：<name>`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST treat the marker as bounded explicit unknown-skill evidence
- AND the extracted name MUST flow through the same canonical skill-name normalization used by
  `missing skill: <name>` evidence
- AND generic discovery-gap prose without a named skill candidate MUST remain bounded meta-skill
  evidence rather than ordinary new-skill evidence

#### Scenario: hook timing budget overruns route to quality gate owner

- GIVEN retained hook timing telemetry records approved pre-commit or pre-push JSONL events
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include an `evidence_existing_skill` row for `di-effect-quality-gate-triage`
  only when the latest parseable hook timing event in that file has top-level `budget_exceeded=true`
- AND the row MUST use an issue that identifies a hook timing residual
- AND the row MUST preserve source paths and compact source details when present
- AND earlier budget overruns followed by a later in-budget hook timing event MUST NOT emit a
  current skill opportunity row

#### Scenario: skill-sync projects evidence owner and source context

- GIVEN `di-effect repo opportunity skill-scan` emits an evidence-backed meta-skill opportunity row
- WHEN `di-effect repo opportunity skill-sync` projects local task rows
- THEN the projected task MUST name `di-effect-skill-portfolio-governance` as `owner_skill`
- AND the projected task MUST preserve source opportunity id, severity, evidence, category,
  source-count, and source paths when present
- AND the projected task MUST preserve the meta-skill kind when present
- AND the projected task MUST include a conservative recommended action that evaluates existing
  skill portfolio proof, scanner, and evolution mechanics before creating, splitting, or renaming
  skills

#### Scenario: hook timing evidence uses structured budget-overrun fields

- GIVEN retained hook timing telemetry records JSONL rows under approved hook timing evidence files
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN it MUST classify hook timing budget evidence from the latest parseable row's top-level
  `budget_exceeded` boolean field
- AND rows without top-level `budget_exceeded=true` MUST NOT emit hook timing skill opportunity rows
- AND nested diagnostic fields or textual tokens inside hook timing files MUST NOT trigger hook
  timing skill opportunity rows

#### Scenario: hook timing budget evidence preserves source detail

- GIVEN retained hook timing telemetry records JSONL rows under approved hook timing evidence files
- AND the latest parseable row has top-level `budget_exceeded=true`
- AND that row carries string `budget_violations`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the emitted quality-gate opportunity row MUST preserve those budget violation strings as
  source detail for the hook timing evidence file
- AND `di-effect repo opportunity skill-sync` MUST preserve that source detail and
  `di-effect-quality-gate-triage` ownership in the projected task row

#### Scenario: hook timing skipped stages do not close stage residuals

- GIVEN retained hook timing telemetry records a top-level budget overrun for a specific stage such
  as `policy_full`
- AND a subsequent parseable hook timing row has top-level `budget_exceeded=false`
- AND that subsequent row reports `stage_seconds.policy_full=0.0` because the stage did not run
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the earlier `policy_full` timing residual MUST remain live
- AND the emitted opportunity row MUST remain owned by `di-effect-quality-gate-triage`
- AND a subsequent non-overrun row MAY close that residual only when it carries positive timing
  evidence for the violated stage

#### Scenario: remote CI scheduler residual routes to existing skill owner

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the last parseable remote CI observation in file order reports a scheduler residual, manual
  retry requirement, retry requirement, or stuck remote `created` state
- AND stuck remote `created` state MAY be proven by explicit age seconds or by provider `created_at`
  plus an `observed_at`, `checked_at`, or `detected_at` timestamp at least 300 seconds after
  creation
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the emitted opportunity row MUST name `di-effect-ci-runtime-parity-diagnosis` as the owning
  skill
- AND the row MUST preserve provider, pipeline or run id, ref, status, retry posture, recovery
  action, and explicit or derived age as source detail when present
- AND `di-effect repo opportunity skill-sync` MUST preserve that source detail in the projected task
  row

#### Scenario: closed remote CI scheduler residual stays silent

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the last parseable remote CI observation in file order no longer reports a scheduler residual,
  manual retry requirement, retry requirement, or stuck remote `created` state
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN it MUST NOT emit a live opportunity row for older remote CI scheduler residual rows in the
  same evidence file

#### Scenario: skill proof ledger uses repository policy format

- GIVEN `.config/tooling/repo/skill_proofs.toml` is the single skill-proof ledger
- WHEN `di-effect repo opportunity skill-scan` or `di-effect repo opportunity skill-proof` loads
  proof suites
- THEN the loader MUST use the canonical TOML helper
- AND the proof runner MUST preserve the same suite, case, relation, coverage, and report semantics
  previously attached to the centralized proof ledger
- AND proof validation MUST NOT replace activation contracts, skill interfaces, or proof report
  semantics

#### Scenario: retired skill proof YAML is rejected

- GIVEN `.config/tooling/repo/skill_proofs.yaml` exists in tracked or changed scope
- WHEN `di-effect repo check quality format-selection` evaluates that scope
- THEN the format-selection gate MUST fail with guidance to use
  `.config/tooling/repo/skill_proofs.toml`

#### Scenario: stale skill proof projection becomes a portfolio opportunity

- GIVEN local `var/artifacts/skills/proof_report.json` or `var/artifacts/skills/proof_report.md`
  exists
- AND the existing projection no longer matches the current computed skill proof report
- WHEN `di-effect repo opportunity skill-scan` builds the skill opportunity report
- THEN it MUST emit an `evidence_existing_skill` row for `di-effect-skill-portfolio-governance` with
  issue `stale_skill_proof_projection`
- AND the row MUST preserve the stale projection path or paths
- AND the row MUST name `di-effect repo opportunity skill-proof` as the repair command
- AND missing ignored local proof projection files MUST NOT emit a freshness opportunity

#### Scenario: hook timing overrun preserves matching policy timing context

- GIVEN the latest parseable hook timing row has a top-level budget overrun for full policy
- AND retained bounded policy timing rows include a matching full-policy timing observation
- WHEN `di-effect repo opportunity skill-scan` builds source detail for the hook timing residual
- THEN the emitted quality-gate opportunity row MUST preserve the hook budget violation
- AND it SHOULD append compact policy timing context including wall time, cache mix, executed count,
  and the slowest executed policy steps
- AND stale or unmatched policy timing rows MUST NOT be attached as if they explained the hook
  timing residual

#### Scenario: hook timing policy context preserves cache-hit overhead

- GIVEN the latest parseable hook timing row has a top-level budget overrun for full policy
- AND retained bounded policy timing rows include a matching full-policy timing observation with
  slow cache-hit steps
- WHEN `di-effect repo opportunity skill-scan` builds source detail for the hook timing residual
- THEN the emitted quality-gate opportunity row MUST preserve bounded slow cache-hit step labels and
  durations
- AND those cache-hit details MUST remain diagnostic timing evidence rather than a new skill, budget
  exception, or parallel backlog

#### Scenario: GitLab dependency trace capture stays separate from hook timing context

- GIVEN a hosted GitLab pipeline has a failed job whose trace contains a bounded dependency-fetch
  failure pattern such as pip `IncompleteRead`
- WHEN `di-effect ci evidence gitlab-pipelines --include-jobs --include-failed-job-traces` captures
  that pipeline
- THEN the command MUST append a `remote_ci_job_observation` row under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the row MUST include provider, pipeline id, job id/name, ref, SHA, status, failure category,
  dependency source, failure pattern, retry posture, recovery action, and compact log excerpt when
  those facts are available
- AND `di-effect repo opportunity skill-scan` MUST route the unresolved job residual to
  `di-effect-ci-runtime-parity-diagnosis`
- AND the capture command MUST NOT cancel, retry, create, or otherwise mutate remote pipelines or
  jobs

### Requirement: Skill References Share External Adoption Trust Boundary

Skill opportunity discovery MUST apply the same external skill adoption trust-boundary requirement
to bundled skill references that it applies to `SKILL.md`.

#### Scenario: bundled reference mentions external skill source without trust boundary

- GIVEN a tracked skill bundles `references/*.md`
- AND one bundled reference mentions external or third-party skill sources, skill marketplaces,
  installable skills, GitHub repo paths, or `$CODEX_HOME/skills`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST require that reference file to name provenance, trusted-source review,
  pinned revision, approval, checksum, or allowlist boundaries
- AND missing trust-boundary guidance MUST emit an `external_skill_without_trust_boundary` row
  naming the reference file

#### Scenario: bundled reference carries explicit trust boundary

- GIVEN a tracked skill bundles `references/*.md`
- AND one bundled reference mentions external skill adoption together with provenance,
  trusted-source review, pinned revision, approval, checksum, or allowlist guidance
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST NOT emit `external_skill_without_trust_boundary` for that reference file

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not prompt-sized source documents, and MUST keep storage/query posture visible without introducing
new storage backends before evidence shows a concrete query need.

#### Scenario: large JSONL evidence keeps the latest bounded signals visible

- GIVEN a runtime evidence JSONL file grows beyond the generic small-file scan threshold
- WHEN skill evidence mining evaluates approved append-only evidence streams
- THEN it MUST inspect a bounded recent window rather than dropping the file entirely
- AND the opportunity report MUST include compact source details instead of embedding the full log

#### Scenario: bounded queries avoid full stream materialization

- GIVEN an MCP, policy timing, Chronicle runtime, or workflow metrics query needs only recent,
  matching, or aggregate rows
- WHEN the query reads an append-only JSONL stream
- THEN it MUST use a streaming or row+byte-bounded tail read path
- AND it MUST NOT require loading the entire stream into memory before filtering

#### Scenario: tail windows bound both rows and bytes

- GIVEN an append-only JSONL stream contains large rows that can exceed prompt-sized context when
  read as a row-count-only tail window
- WHEN an agent-facing evidence consumer reads recent JSONL rows
- THEN the consumer MUST constrain both the maximum row count and the maximum bytes read from the
  tail of the file
- AND partial prefix rows created by the byte boundary MUST be discarded rather than parsed as
  evidence

#### Scenario: faster JSON parsing is optional and canonical

- GIVEN the optional `orjson` dependency is installed through the existing stdlib optional
  dependency registry
- WHEN repository JSON/JSONL parsing runs through canonical stdlib JSON helpers
- THEN it MAY use `orjson` for parsing
- AND it MUST preserve the standard-library fallback without introducing a second JSON API surface

#### Scenario: remote CI evidence consumes bounded JSONL rows directly

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the file grows beyond the generic small-file scan threshold
- WHEN `di-effect repo opportunity skill-scan` evaluates that approved stream
- THEN it MUST parse a row+byte-bounded recent row window through canonical JSONL mapping helpers
- AND it MUST NOT reconstruct the full JSONL stream as a prompt-sized text document before
  classifying the remote CI posture

#### Scenario: Chronicle skill evidence uses bounded row projection

- GIVEN the local Chronicle fact stream exists at `var/system/chronicle.jsonl`
- AND recent Chronicle rows include generic skill-discovery gap prose or an explicit missing-skill
  marker
- WHEN `di-effect repo opportunity skill-scan` mines retained execution evidence
- THEN the scanner MUST parse a row+byte-bounded recent Chronicle row window through canonical JSONL
  helpers
- AND it MUST project only compact text-bearing Chronicle fields before classifying skill evidence
- AND it MUST NOT reconstruct the full Chronicle JSONL stream as a prompt-sized text document

#### Scenario: skill opportunity report audits JSONL storage posture

- GIVEN `di-effect repo opportunity skill-scan` builds its report
- WHEN JSONL files exist under approved runtime evidence roots
- THEN the report MUST include a read-only evidence storage audit
- AND the audit MUST record stable size class, stream role, query strategy, status, and recommended
  action
- AND the audit MUST record the bounded tail byte limit used for JSONL sample inspection
- AND exact file size and bounded tail-sample size MUST be preserved for actionable projection
  candidate rows rather than for every routine append-only stream
- AND the audit MUST skip cache, temp, test, and virtualenv residue

#### Scenario: known append-only evidence streams remain bounded

- GIVEN a known append-only stream such as Chronicle, remote CI pipeline evidence, hook timing
  events, policy timing history, or MCP events grows beyond the small-file threshold
- WHEN the skill opportunity report audits JSONL storage posture
- THEN the stream MUST be classified by its known bounded reader strategy
- AND the report MUST NOT create a live skill opportunity solely because that known stream is large
- AND routine appends that keep the same storage class MUST NOT make the skill opportunity artifact
  drift solely because exact byte counts or tail sample lengths changed

#### Scenario: unclassified large evidence JSONL routes to existing owner

- GIVEN a large unclassified JSONL stream exists under `var/evidence`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST emit an `evidence_existing_skill` opportunity for
  `di-effect-skill-portfolio-governance`
- AND the row MUST preserve the source path, file size, bounded tail-sample size, and missing
  bounded-reader/projection detail
- AND the row MUST NOT create a new skill or require a new datastore before the stream owner is
  classified

#### Scenario: parser speed does not override storage shape

- GIVEN evidence storage audit finds large JSONL streams
- WHEN the scanner renders storage guidance
- THEN it MUST preserve the policy that optional `orjson` can only enter through canonical JSON
  helpers after profiling evidence
- AND it MUST distinguish parser speed from storage/query shape, bounded reads, and projections

#### Scenario: bounded storage posture stays stable across routine appends

- GIVEN a known append-only stream such as policy timing history has a declared bounded reader
- WHEN new rows are appended without changing the stream's storage class or projection posture
- THEN the skill opportunity report MUST keep the same bounded storage posture
- AND bounded stream size classes SHOULD use decision thresholds such as the large-stream threshold
  rather than small prompt-size buckets
- AND `skill-scan --check` MUST NOT fail solely because exact byte counts, tail row counts, or tail
  sample byte counts changed

#### Scenario: exact storage metrics stay scoped to projection candidates

- GIVEN a large unclassified evidence JSONL stream has no declared bounded reader or projection
- WHEN the skill opportunity report audits JSONL storage posture
- THEN the resulting projection candidate row MUST preserve exact file size and bounded tail-sample
  size for owner follow-up
- AND known bounded stream rows MUST use stable size classes instead of exact volatile counters

#### Scenario: bounded size classes use decision thresholds

- GIVEN a known bounded append-only evidence stream receives routine small appends
- WHEN the append does not change the stream's large/projection posture
- THEN the skill opportunity storage audit MUST keep the same decision size class
- AND the audit MUST NOT use small prompt-size buckets as tracked posture for known bounded streams

#### Scenario: agentic workflow metrics use a bounded Chronicle window

- GIVEN `var/system/chronicle.jsonl` contains append-only task and lease facts
- WHEN agentic workflow weekly metrics summarize task throughput
- THEN the metrics reader MUST use a row+byte-bounded Chronicle tail window through the canonical
  JSONL helper
- AND the generated metrics artifact MUST retain the selected row limit, byte limit, sampled row
  count, source stream, and repo-relative Chronicle path
- AND the metrics path MUST NOT scan the full Chronicle stream just to produce routine agent-facing
  evidence

#### Scenario: skill opportunity report exposes row and byte sample limits

- GIVEN `di-effect repo opportunity skill-scan` builds its Markdown report
- WHEN JSONL files exist under approved runtime evidence roots
- THEN the report MUST include the configured tail sample row limit
- AND the report MUST include the configured tail sample byte limit
- AND known bounded streams MUST remain summarized by stable size class and bounded reader strategy
  rather than volatile exact row counters

#### Scenario: skill opportunity report exposes large-stream tail-window posture

- GIVEN `di-effect repo opportunity skill-scan` audits a large known bounded JSONL evidence stream
- WHEN the report samples that stream with the configured row and byte limits
- THEN the storage audit row MUST expose a stable effective tail-window posture such as
  `row_limited`, `byte_limited`, or `complete_file`
- AND the Markdown report MUST render that posture beside the tail sample summary
- AND known bounded stream rows MUST NOT expose volatile exact sampled row counts or exact sampled
  byte counts
- AND projection candidate rows MUST continue to preserve exact file size and bounded tail-sample
  size for owner follow-up

#### Scenario: bounded stream report ordering ignores routine exact byte changes

- GIVEN multiple known bounded append-only evidence streams are in the same stable decision size
  class
- WHEN routine appends change their relative exact byte sizes without changing storage class,
  bounded reader strategy, or projection posture
- THEN the skill opportunity storage audit MUST keep deterministic row ordering based on stable
  report posture and repo-relative path
- AND `skill-scan --check` MUST NOT fail solely because hidden exact byte counts changed the
  relative order of known bounded stream rows

### Requirement: Skill Opportunity Evidence Mining Is Bounded And Taxonomic

Skill opportunity discovery MUST mine bounded runtime evidence into stable opportunity categories
without creating new skill subjects from generic discovery-loop prose.

#### Scenario: skill discovery gap evidence preserves source detail

- GIVEN retained text evidence mentions new skill discovery, skill opportunity discovery, skill
  self-discovery, or equivalent Chinese operating-language phrases
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN it MUST classify the signal as `candidate:meta:evaluate`
- AND the emitted opportunity row MUST preserve the matched discovery signal as source detail
- AND `di-effect repo opportunity skill-sync` MUST preserve that source detail in the projected task
  row

#### Scenario: Chronicle discovery gap evidence remains evaluative

- GIVEN recent Chronicle evidence says new skill discovery, skill opportunity discovery, skill
  self-discovery, or equivalent Chinese operating-language phrases
- AND the evidence does not name an explicit missing skill candidate
- WHEN `di-effect repo opportunity skill-scan` mines retained execution evidence
- THEN the report MUST include a `meta_skill_evidence` row with category `evidence_meta_skill`
- AND the row MUST classify the signal as the bounded `evaluate` meta-skill family

#### Scenario: Chronicle explicit missing-skill evidence remains a candidate

- GIVEN recent Chronicle evidence uses an explicit missing-skill marker with a bare unknown skill
  name
- WHEN `di-effect repo opportunity skill-scan` mines retained execution evidence
- THEN the scanner MUST normalize the candidate with the repo skill namespace when appropriate
- AND the report MUST include an `unmapped_skill_invocation` row with category `evidence_new_skill`

#### Scenario: meta-skill evidence rows use the portfolio owner

- GIVEN retained evidence maps to a bounded meta-skill family such as `evaluate`, `compose`,
  `lifecycle`, `represent`, or `safety`
- WHEN `di-effect repo opportunity skill-scan` emits the opportunity row
- THEN the row MUST name `di-effect-skill-portfolio-governance` as `skill`
- AND the row MUST preserve the family name in `meta_skill_kind`
- AND the row id MUST remain unique per meta-skill kind
- AND the scanner MUST NOT present the meta family as an ordinary candidate skill name

#### Scenario: skill opportunity report exposes bounded skill-system convergence posture

- GIVEN `di-effect repo opportunity skill-scan` builds the skill opportunity report
- WHEN the report has current opportunity rows, evidence storage audit, coverage matrix, and
  skill-proof posture available
- THEN it MUST include one derived `skill_system_convergence` object
- AND that object MUST summarize Phase 0 through Phase 6 residual families for activation discovery,
  proof relations, evidence storage, gate layering, CI runtime evidence, repo governance surfaces,
  and GitLab project governance
- AND each family row MUST name `closed`, `known_residual`, or `deferred_owned` status plus an
  owning existing skill and next gate
- AND the Markdown report MUST render the same bounded convergence posture without creating a new
  skill, proof ledger, registry, or datastore authority

### Requirement: Remote CI Evidence Routes Runtime Residuals To Existing Skill Owners

Remote CI evidence mining MUST route hosted CI scheduler and runtime residuals to the existing CI
runtime parity skill instead of creating new skills or generic backlog rows.

#### Scenario: stale GitLab created scheduler residual preserves assignment facts

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the latest parseable remote CI observation reports a GitLab pipeline stuck in `created`
- AND the observation includes concrete stuck-age or explicit residual evidence
- AND the observation includes job assignment facts such as `created_job_count`,
  `null_runner_job_count`, `null_queued_duration_job_count`, `tags_missing`, and
  `resource_group_missing`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the emitted opportunity row MUST name `di-effect-ci-runtime-parity-diagnosis` as the owning
  skill
- AND the row MUST preserve the assignment facts, tag/resource-group posture, runner posture,
  emulator proof status, retry action, and recovered status as source detail when present
- AND unresolved stale-created evidence with successful local emulator proof and ready runner
  posture MUST preserve a derived scheduler-assignment classification and recommended recovery
  action as source detail

#### Scenario: successfully recovered stale GitLab scheduler observation stays silent

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the latest parseable remote CI observation records an original stale `created` pipeline
- AND the same observation records a concrete recovery action and `recovered_status=success`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN it MUST NOT emit a live opportunity row for that closed scheduler incident
- AND future recovery analysis MUST rely on the retained fact row or Chronicle evidence rather than
  creating a new skill or backlog row

#### Scenario: GitLab pipeline status capture closes stale scheduler residuals

- GIVEN retained remote CI pipeline evidence records a stale GitLab `created` scheduler residual
- WHEN `di-effect ci evidence gitlab-pipelines` captures a subsequent GitLab pipeline observation
  whose status is `success`
- THEN the command MUST append a `remote_ci_pipeline_observation` row under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND `di-effect repo opportunity skill-scan` MUST treat that subsequent clean observation as
  closure evidence rather than continuing to emit a live scheduler residual opportunity
- AND the capture command MUST NOT cancel, retry, create, or otherwise mutate remote pipelines

#### Scenario: retried GitLab failed jobs remain evidence-visible

- GIVEN a GitLab pipeline job fails with a dependency-fetch trace
- AND the job is retried successfully before evidence capture runs
- WHEN `di-effect ci evidence gitlab-pipelines --include-failed-job-traces` captures that pipeline
- THEN the GitLab jobs request MUST include retried jobs
- AND the failed job observation MUST preserve the bounded failure pattern and trace excerpt
- AND the successful retry job observation MUST be appended after the failed job observation
- AND `di-effect repo opportunity skill-scan` MUST be able to treat the subsequent successful retry
  row as closure evidence for the same pipeline runtime residual

#### Scenario: current public branch success evidence must be retained

- GIVEN retained remote CI pipeline evidence exists under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND local public refs `dev` and `master` resolve to current SHAs
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN absence of a successful retained pipeline observation for each current ref/SHA MUST emit an
  opportunity owned by `di-effect-ci-runtime-parity-diagnosis`
- AND the emitted source detail MUST name each missing public ref and short SHA
- AND a subsequent successful retained pipeline observation for the same ref/SHA MUST close that
  freshness residual
- AND the scanner MUST perform this check from local refs and retained evidence only, without
  calling hosted CI provider APIs

#### Scenario: current public branch success evidence uses published refs

- GIVEN retained remote CI pipeline evidence exists under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND local remote-tracking refs `origin/dev` and `origin/master` resolve to current published SHAs
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN absence of a successful retained pipeline observation for each published public ref/SHA MUST
  emit an opportunity owned by `di-effect-ci-runtime-parity-diagnosis`
- AND the emitted source detail MUST use report labels `dev` and `master`
- AND unpublished local `dev` or `master` commits ahead of the remote-tracking refs MUST NOT create
  an impossible pre-push freshness residual
- AND the scanner MUST perform this check from local remote-tracking refs and retained evidence
  only, without calling hosted CI provider APIs

#### Scenario: GitLab ref-list evidence capture preserves temporal append order

- GIVEN `di-effect ci evidence gitlab-pipelines` captures GitLab pipelines from a list endpoint such
  as `--ref dev` or `--ref master`
- AND the provider returns multiple pipelines in newest-first order
- WHEN the command appends `remote_ci_pipeline_observation` and optional `remote_ci_job_observation`
  rows to `var/evidence/ci/remote-pipelines.events.jsonl`
- THEN it MUST append older pipeline observation blocks before newer pipeline observation blocks
- AND each pipeline block MUST keep the pipeline row before that pipeline's job rows
- AND retried job observations within a pipeline MUST still append the failed job before the
  subsequent successful retry job
- AND the command MUST remain read-only against the hosted provider

#### Scenario: GitLab multi-ref evidence capture preserves batch temporal order

- GIVEN `di-effect ci evidence gitlab-pipelines` captures GitLab pipelines from multiple list
  endpoints in one invocation, such as `--ref dev --ref master`
- AND the provider returns a bounded page of pipelines for each requested ref
- WHEN the command appends `remote_ci_pipeline_observation` and optional `remote_ci_job_observation`
  rows to `var/evidence/ci/remote-pipelines.events.jsonl`
- THEN it MUST append all collected pipeline observation blocks from older provider creation time to
  newer provider creation time across the whole command invocation
- AND each pipeline block MUST keep the pipeline row before that pipeline's job rows
- AND retried job observations within a pipeline MUST still append the failed job before the
  subsequent successful retry job
- AND the command MUST remain read-only against the hosted provider

### Requirement: Root Project Documentation Surfaces Resolve Through Skill Activation

Provider-discovered root project documentation surfaces MUST be covered by the skill activation
contract when they become tracked canonical knowledge surfaces.

#### Scenario: root changelog and contribution guide activate knowledge governance

- GIVEN root `CHANGELOG.md` or `CONTRIBUTING.md` is changed
- WHEN `di-effect control-plane check skill-activation --working-tree-scope` resolves active skills
- THEN `di-effect-knowledge-surface-governance` MUST cover the changed root path
- AND the path MUST NOT appear as an uncovered activation-contract issue

#### Scenario: required root project paths remain explicit

- GIVEN root project documentation surfaces are promoted to canonical tracked files
- WHEN `.config/tooling/repo/skill_activation_contracts.toml` declares required paths
- THEN `CHANGELOG.md` and `CONTRIBUTING.md` MUST be listed explicitly
- AND the activation contract MUST keep using existing skill owners instead of adding a new
  project-surface skill

### Requirement: Textual Existing-Skill Residual Evidence Routes To Existing Owners

Skill opportunity evidence mining MUST classify concrete retained text residuals under existing
skill owners when the subject is already owned by the activation contract.

#### Scenario: Vale prose duplicate output routes to quality gate triage

- GIVEN retained text evidence mentions repeated Vale or prose-gate output
- AND the evidence names duplicate or repeated diagnostics rather than a hosted-only runtime drift
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST emit an `evidence_existing_skill` row for `di-effect-quality-gate-triage`
- AND the row MUST preserve compact source detail for the matched local output duplication signal
- AND the scanner MUST NOT create a new Vale, prose, or skill-portfolio owner from that evidence

#### Scenario: GitLab project surface gaps route to repo infrastructure governance

- GIVEN retained text evidence mentions GitLab project-facing surface gaps such as Wiki missing,
  unverified project status, or missing README, LICENSE, CI/CD, CHANGELOG, or CONTRIBUTING
  visibility
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST emit an `evidence_existing_skill` row for
  `di-effect-repo-infrastructure-governance`
- AND the row MUST preserve compact source detail for the matched GitLab project-surface signal
- AND the scanner MUST NOT create a new project-surface skill before the existing infrastructure
  owner evaluates the evidence

#### Scenario: Chronicle singular notes are mined as bounded text evidence

- GIVEN the local Chronicle fact stream contains a recent row with `note` text under the row or
  payload
- AND that text contains a concrete skill-opportunity or existing-skill residual signal
- WHEN `di-effect repo opportunity skill-scan` mines Chronicle evidence
- THEN the scanner MUST project the singular `note` field through the same bounded Chronicle text
  projection as `notes`
- AND the scanner MUST keep the Chronicle read row and byte bounded

#### Scenario: generated skill opportunity history does not replay existing-skill residual rows

- GIVEN recent skill opportunity history under `var/artifacts/skills/history/opportunities_*.json`
  contains an already-rendered `evidence_existing_skill` row
- AND that rendered row text mentions a GitLab project-surface residual such as missing CHANGELOG
  visibility
- WHEN `di-effect repo opportunity skill-scan` mines recent skill history
- THEN the scanner MUST NOT emit a new GitLab project-surface opportunity from that generated
  history snapshot
- AND the scanner MAY still mine bounded meta-skill learning signals from recent skill history

### Requirement: MCP Smoke Event Streams Stay Bounded

Skill opportunity evidence storage audit MUST classify MCP smoke event streams as known bounded MCP
service evidence streams instead of waiting for size growth to create unclassified projection
candidates.

#### Scenario: nested MCP smoke event stream keeps bounded storage posture

- GIVEN a JSONL stream exists at `var/tools/mcp/<profile>/mcp_servers/events.jsonl`
- WHEN `di-effect repo opportunity skill-scan` audits evidence storage posture
- THEN the stream MUST be classified as a bounded MCP event fact stream
- AND the audit MUST use stable size-class posture rather than exact volatile byte counters
- AND routine growth of that known stream MUST NOT create an evidence-storage projection candidate

#### Scenario: control-plane MCP server runtime events are not service evidence

- GIVEN a JSONL stream exists at `var/tools/control_plane/mcp_servers/events.jsonl`
- AND the stream grows beyond the generic small-file scan threshold
- WHEN `di-effect repo opportunity skill-scan` audits evidence storage posture
- THEN the audit MUST NOT classify that stream as bounded MCP service evidence solely because it is
  an MCP server runtime log
- AND the audit MUST route it as an unclassified projection candidate until a bounded reader,
  compaction rule, or projection is declared for that stream
- AND the emitted opportunity MUST keep the existing `di-effect-skill-portfolio-governance` owner
  rather than creating a new MCP runtime skill

### Requirement: Agent Session Output Is State-Sensitive

Agent-facing output rules MUST converge by task state: proven closeout summarizes evidence and
residual risk without manufacturing open-ended next steps, while blocked, planning, or residual work
keeps next steps bounded to real remaining actions.

#### Scenario: completed closeout does not manufacture a roadmap

- GIVEN an agent has completed implementation, validation, archive closeout, publication, and
  required remote observation for the requested batch
- AND no blocker or residual follow-up is required for that batch
- WHEN the agent renders the user-facing closeout response
- THEN the response MUST summarize completed work, key decisions, evidence, and residual risks or
  blockers
- AND it MUST NOT include a comprehensive Next Steps roadmap solely because a generic output rule
  requires one
- AND it MAY state that no residual next action remains for the completed batch

#### Scenario: residual or planning output keeps next steps bounded

- GIVEN the user asks for planning guidance or the current batch still has blocked, deferred, or
  release/operations follow-up work
- WHEN the agent renders Next Steps
- THEN those steps MUST be tied to concrete residual work, blockers, verification, release, or
  operations follow-up
- AND the agent MUST NOT expand a completed narrow batch into an unrelated repo-wide roadmap

#### Scenario: machine workflow artifacts remain actionable

- GIVEN a generated workflow, handoff, or proof artifact has a schema field named `next_steps`
- WHEN the artifact is validated as machine-readable evidence
- THEN that artifact MAY still require non-empty actionable next-step rows
- AND that artifact requirement MUST NOT force every user-facing closeout response to include a
  comprehensive roadmap after proven completion

### Requirement: Active Reference Surfaces Use Semantic Link And Guideline Routes

Agent-facing rules and active repository reference documents MUST use semantic Markdown reference
keys and MUST keep guideline route steps bound to the declared taxonomy owner. Guideline reference
pages MUST also keep their reference-only role in the document `Contract`, configured route steps
MUST name at least one load target, and activation routes MUST remain MECE over decision material.

#### Scenario: config and reference docs reject ordinal reference keys

- GIVEN an active Markdown document under `.config/` or `docs/guides/reference/`
- AND the path is not archived historical evidence
- WHEN semantic Markdown reference-label validation evaluates reference-style link uses or
  definitions for that configured surface
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND accepted keys MUST use the configured `<prefix>-<meaning>` taxonomy from
  `.config/tooling/repo/doc_native_markdown.toml`
- AND visible role labels such as `source` or `reference` MUST still be rejected when they hide the
  target role

#### Scenario: guideline routes resolve to one declared taxonomy category

- GIVEN guideline route steps are declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `di-effect control-plane check guide` evaluates guideline taxonomy
- THEN every route target MUST already be classified by the same guideline taxonomy owner
- AND route targets MUST point to decision or reference material
- AND entrypoint, index, metadata, or unclassified guideline files MUST NOT own the decision route

#### Scenario: guideline route proof assertions track taxonomy-owned targets

- GIVEN a contract proof asserts a configured guideline route target
- WHEN the route target is loaded from `.config/tooling/repo/agent_guide_contract.toml`
- THEN the proof MUST assert the same decision or reference material path loaded by the policy
- AND it MUST NOT assert an index or entrypoint path as a compatibility fallback

#### Scenario: guideline appendix contracts and route steps stay semantically closed

- GIVEN a guideline route step is declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN the guide contract policy loads route-step rows
- THEN each route step MUST include at least one normalized path target
- AND empty route-step path lists MUST fail policy loading before rendered guideline routes can
  produce a blank load column
- GIVEN a live reference page under `rules/guidelines/reference/`
- WHEN `di-effect control-plane check guide` evaluates the document contract
- THEN the reference page MUST declare the configured `reference-only` role marker in its `Contract`
  section
- AND a marker outside the `Contract` section MUST NOT satisfy the reference role contract

#### Scenario: guideline physical taxonomy mirrors the taxonomy owner

- GIVEN the guideline taxonomy declares decision, reference, and metadata path categories in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN guideline Markdown documents are stored under `rules/guidelines/`
- THEN decision pages MUST live under `rules/guidelines/decision/`
- AND reference pages MUST live under `rules/guidelines/reference/`
- AND metadata authoring pages MUST live under `rules/guidelines/metadata/`
- AND legacy `rules/guidelines/appendices/` paths MUST NOT remain active guideline surfaces
- AND active guideline file names MUST use kebab-case path segments rather than underscore-based
  historical names

#### Scenario: guideline activation route stays MECE over decision material

- GIVEN guideline route steps and decision paths are declared in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `di-effect control-plane check guide` evaluates guideline taxonomy
- THEN each route step name MUST be unique
- AND each route target path MUST appear in at most one route step
- AND every configured decision path MUST appear in exactly one route step
- AND reference paths MAY appear as optional lookup targets only when they remain unique and
  taxonomy-owned

#### Scenario: guide contract default tests cover canonical path labels

- GIVEN `.config/tooling/repo/agent_guide_contract.toml` declares canonical path labels for guide
  authority rows
- WHEN the default guide contract policy loading test evaluates those rows
- THEN the test MUST assert the configured canonical path labels rather than pre-convergence labels
- AND stale path-label expectations MUST fail in Python portability lanes before merge

### Requirement: Agent Harness Surface Maps Stay Bounded To Tao Layers

Harness surface maps MUST classify repository agent-harness surfaces by Tao layer, authority axis,
canonical paths, negative ownership boundaries, external reference posture, conversation coverage,
review triggers, feedback loops, and claim-bound residue status. They MUST NOT promote external
workflow vocabulary into agent activation authority, collapse neighboring surfaces into one
mechanism, or treat host-specific wrapper roots as canonical repository truth.

#### Scenario: harness map covers the full surface family

- GIVEN an agent or maintainer evaluates repository agent harness scope
- WHEN the harness surface map is inspected
- THEN it MUST cover Tao, agent entrypoints, active directives, OpenSpec, tracked skills, MCP,
  control-plane runtime, task worktrees, proof lanes, Chronicle, machine manifests, and completion
  claim projections
- AND it MUST classify each covered surface by Tao layer
- AND it MUST state what each surface must not own

#### Scenario: external harness references remain evidence

- GIVEN the harness map cites external projects or protocols such as OpenSpec upstream, Spec Kit,
  Superpowers, or MCP
- WHEN those references are used in repository analysis
- THEN they MUST remain evidence or comparison models
- AND they MUST name bounded mechanism facets that explain the harness pattern being absorbed
- AND they MUST name repo-local projection refs where that mechanism is represented
- AND they MUST NOT become repository authority without a separate governed transition

#### Scenario: long-context harness conclusions expose coverage and residue

- GIVEN an agent or maintainer synthesizes a broad or long-running agent-harness discussion
- WHEN the conclusion is projected into tracked repository artifacts
- THEN it MUST identify the source corpus or mapped surface families used for the conclusion
- AND it MUST distinguish accepted design, rejected authority models, and future candidate changes
- AND it MUST NOT present a local projection, prompt pattern, workflow phase, or tool adapter as
  full harness coverage without naming the remaining mapped residue

#### Scenario: local harness implementation does not imply full coverage

- GIVEN a local implementation improves one agent-facing harness projection
- WHEN closeout or analysis claims harness coverage
- THEN the claim MUST distinguish the improved local projection from the wider harness surface map
- AND it MUST NOT imply full harness coverage unless the mapped surface families have been
  explicitly evaluated or excluded

#### Scenario: authority map names normative authority references without owner suffixes

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares the map authority block
- WHEN `di-effect repo check governance agent-harness-surface-map` validates the authority paths
- THEN the normative OpenSpec authority path MUST be keyed as `normative_authority_ref`
- AND the checker MUST NOT require or preserve a `normative_owner` key

#### Scenario: external harness references carry observed dates

- GIVEN the harness map cites external projects or protocols such as OpenSpec upstream, Spec Kit,
  Superpowers, or MCP
- WHEN `di-effect repo check governance agent-harness` validates those references
- THEN each external reference row MUST carry an `observed_date`
- AND the observed date MUST use `YYYY-MM-DD`
- AND each external reference row MUST carry non-empty bounded `mechanism_facets`
- AND each external reference row MUST carry non-empty `repo_projection_refs` to map fields or
  repository artifacts
- AND each `repo_projection_refs` entry that points at a repository Markdown artifact with a
  `#anchor` MUST resolve that anchor to a heading in the artifact
- AND `repo_projection_refs` entries with anchors MUST NOT point at non-Markdown artifacts
- AND the check MUST NOT fetch remote references during local validation

#### Scenario: external harness projection refs resolve markdown anchors

- GIVEN an external harness reference row declares `repo_projection_refs`
- WHEN a projection ref points at a repository Markdown artifact with a `#anchor`
- THEN the agent harness doctor MUST require that anchor to resolve to a heading in that artifact
- AND a projection ref with an anchor MUST NOT point at a non-Markdown artifact
- AND map-field projection refs without repository paths MUST remain valid field-level refs

#### Scenario: doctor validates context proof refs

- GIVEN the harness map declares completeness tests and coverage findings
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN every completeness-test row MUST carry non-empty repository-local `proof_refs`
- AND every coverage-finding row MUST carry non-empty repository-local `proof_refs`
- AND those refs MUST obey the same repository artifact and Markdown-anchor validation used by other
  harness proof refs

#### Scenario: doctor validates conversation proof refs

- GIVEN the harness map declares conversation constraints
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN every conversation-constraint row MUST carry non-empty repository-local `proof_refs`
- AND those refs MUST obey the same repository artifact and Markdown-anchor validation used by other
  harness proof refs

### Requirement: Agent Harness Surface Maps Have A Read-Only Doctor

Repository governance checks MUST expose a read-only agent harness surface-map doctor that validates
the machine-readable harness map without creating a new harness authority.

#### Scenario: doctor validates required harness map structure

- GIVEN `docs/_meta/agent_harness_surface_map.json` exists
- WHEN `di-effect repo check governance agent-harness` runs
- THEN it MUST validate the map schema version, Tao chain, required surface family ids, legal Tao
  layers, legal authority axes, bounded external reference ids, surface proof lane refs,
  conversation constraints, completeness tests, coverage findings, and residue status rows
- AND it MUST report missing or duplicate required ids before closeout

#### Scenario: doctor rejects stale harness map schema versions

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries feedback loops, routed review triggers,
  deferred maintenance trigger refs, and surface proof lane refs
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the agent harness map schema version MUST be `4`
- AND a stale v3 map MUST fail before closeout
- AND the check MUST remain read-only and MUST NOT generate runtime state

#### Scenario: doctor validates claim-bound residue status

- GIVEN the harness map declares coverage findings and residue status rows
- WHEN the agent harness check validates residue status
- THEN every coverage finding id MUST be represented by at least one residue status row
- AND each residue row MUST name an owner surface already declared by `surface_families`
- AND each closed residue row MUST include existing bounded proof refs
- AND each open residue row MUST include a next action
- AND each rejected residue row MUST include a rationale

#### Scenario: doctor validates canonical path boundaries

- GIVEN a surface family declares canonical paths
- WHEN the agent harness check inspects those paths
- THEN non-runtime paths MUST exist or glob-match in the current checkout
- AND `var/**` runtime state references MAY be absent in a clean checkout
- AND the check MUST NOT create runtime state while validating the map

#### Scenario: doctor validates surface proof lane refs

- GIVEN a surface family declares canonical paths and proof lane refs
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN every surface family MUST carry non-empty `proof_lane_refs`
- AND each proof lane ref MUST point at a repository-local artifact
- AND proof lane refs MUST NOT point at runtime `var/**` state
- AND proof lane refs MUST NOT create a second lifecycle authority beside OpenSpec or Tao

#### Scenario: doctor preserves external-reference boundaries

- GIVEN the map cites external harness analogues such as OpenSpec upstream, Spec Kit, Superpowers,
  or MCP
- WHEN the agent harness check validates those references
- THEN each reference MUST keep a repository decision that frames it as evidence, reference,
  comparison, or non-authoritative input
- AND the check MUST NOT promote external references into repository authority

#### Scenario: doctor blocks external vocabulary drift in agent authority

- GIVEN the harness map declares external reference models and agent activation authority surfaces
- WHEN `di-effect repo check governance agent-harness` validates those surfaces
- THEN it MUST fail if agent-entrypoint or active-directive authority text contains external
  analogue vocabulary such as `OpenSpec upstream`, `Spec Kit`, or `Superpowers`
- AND it MUST NOT fail for repo-local `OpenSpec` or `MCP` wording
- AND it MUST NOT scan research dossiers or OpenSpec rationale as agent-entrypoint authority

#### Scenario: doctor scans authority text through canonical line readers

- GIVEN the harness map selects agent-entrypoint or active-directive text paths for external
  vocabulary drift checks
- WHEN `di-effect repo check governance agent-harness` reads those paths
- THEN it MUST read line-oriented authority text through the canonical repository text IO boundary
- AND it MUST report line numbers without deriving lines through an ad hoc whole-text split boundary

#### Scenario: doctor rejects stale dossier claims for closed residue

- GIVEN the harness map marks a residue row as `closed`
- AND the map authority block names an analysis dossier
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the check MUST fail if the dossier preserves a known stale "future work" phrase for that
  closed residue
- AND the check MUST NOT fail for unrelated open questions that are not registered stale phrases

#### Scenario: doctor rejects stale research ledger claims for settled residue

- GIVEN the harness map marks a residue row as `accepted` or `closed`
- AND the repository root research ledger has an agent harness row
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the check MUST fail if the research ledger preserves a registered stale "future work" phrase
  for that settled residue
- AND the check MUST NOT infer drift from unrelated `Candidate` research lifecycle status

#### Scenario: doctor validates row-level harness evidence content

- GIVEN the harness map carries external references, conversation constraints, completeness tests,
  coverage findings, and residue rows
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the map-level `last_updated` value MUST be a valid `YYYY-MM-DD` date
- AND each external reference row MUST carry non-empty name, observed pattern, repository decision,
  and observed date content
- AND each external reference observed date MUST NOT exceed the map-level `last_updated` date
- AND each conversation constraint row MUST carry non-empty constraint text and non-empty
  `covered_by` references to map fields or repository artifacts
- AND each completeness test and coverage finding row MUST carry non-empty judgment content

#### Scenario: doctor validates harness evidence ref fragments

- GIVEN the harness map declares `covered_by` refs, `proof_refs`, or residue proof refs
- WHEN a ref points at a repository Markdown artifact with a `#anchor`
- THEN the agent harness doctor MUST require that anchor to resolve to a heading in that artifact
- AND refs that point at `docs/_meta/agent_harness_surface_map.json#field` MUST resolve `field` to a
  top-level field in the harness map
- AND refs with fragments MUST NOT point at other non-Markdown artifacts

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report renders current residue state

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares residue status rows
- WHEN `di-effect repo check governance agent-harness-status` runs
- THEN the command MUST emit a bounded human-readable status report
- AND it MUST include surface counts, residue counts, validation state, and open residue next
  actions
- AND open residue MUST NOT make the command fail when the source map is valid

#### Scenario: status report emits machine JSON

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares residue status rows
- WHEN `di-effect repo check governance agent-harness-status --json` runs
- THEN the command MUST emit one JSON document with source map ref, authority refs, summary, surface
  family projections, external reference projections, external mechanism coverage, residue status
  rows, open residue rows, and validation issues
- AND the JSON report schema version MUST be `13`
- AND the JSON report status MUST be `open_residue` when the source map is valid and at least one
  residue row remains open

#### Scenario: status report projects source map schema version

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares a valid map schema version
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include `map_schema_version` from the source map
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST render the map schema version

#### Scenario: status report projects surface proof lane refs

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares surface proof lane refs
- WHEN the read-only harness status report is built
- THEN each surface family row MUST project `proof_lane_refs`
- AND the summary MUST include the surface proof lane ref count
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST render surface proof lane refs without treating them as
  lifecycle authority

#### Scenario: status report projects external mechanism coverage

- GIVEN the harness surface map declares external reference rows with bounded `mechanism_facets` and
  `repo_projection_refs`
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include `external_mechanism_coverage` grouped by mechanism facet
- AND each coverage row MUST project the external reference ids and repo projection refs that carry
  that facet
- AND the human-readable summary MUST include the external mechanism facet count

#### Scenario: status report artifact posture stays on-demand

- GIVEN the harness status report is derived from the machine-readable harness surface map and
  repository path facts
- WHEN the repository records the status-report artifact posture decision
- THEN the status report MUST remain an on-demand read-only command projection
- AND the decision MUST NOT promote the generated report to a tracked DocOS artifact
- AND tracked artifact promotion MUST require a separate OpenSpec change with source ownership and
  freshness proof

#### Scenario: invalid source map blocks status projection

- GIVEN the harness surface map is missing or invalid
- WHEN the status report command runs
- THEN the command MUST report validation issues
- AND it MUST return non-zero because the status projection cannot be trusted

#### Scenario: status report uses canonical structured report emission

- GIVEN the agent harness status command renders a human-facing report
- WHEN `di-effect repo check governance agent-harness-status` runs without JSON output
- THEN it MUST emit through the canonical structured report lifecycle
- AND it MUST preserve the invalid-report non-zero exit contract when validation issues exist

#### Scenario: status report fixtures include research surface authority

- GIVEN a status report test fixture writes a harness surface map with open residue
- AND harness map validation requires the research surface declared by the map authority
- WHEN the fixture builds a status report projection
- THEN the fixture MUST include `docs/studies/README.md`
- AND the report status MUST remain `open_residue` instead of `invalid`

#### Scenario: status report fixtures include external reference observation dates

- GIVEN a status report test fixture writes a harness surface map with open residue
- AND harness map validation requires external reference rows to declare an `observed_date`
- WHEN the fixture builds a status report projection
- THEN each external reference row in the fixture MUST declare an ISO `YYYY-MM-DD` observation date
- AND the report status MUST remain `open_residue` instead of `invalid`

#### Scenario: status CLI tests ignore report label padding

- GIVEN the agent harness status command renders a human-facing invalid report
- WHEN a test verifies the rendered status field
- THEN the assertion MUST verify the `Status` field and `invalid` value
- AND it MUST NOT bind the exact amount of structured report label padding

#### Scenario: residue projections keep optional fields type-safe

- GIVEN a residue status row includes optional proof refs, next action, or rationale fields
- WHEN the status report builds the residue projection
- THEN the projection helper MUST preserve the `dict[str, object]` return contract
- AND the emitted keys and values MUST remain unchanged for JSON and human report consumers

#### Scenario: human status report renders actionable harness posture

- GIVEN the read-only harness status report contains external mechanism coverage rows, review
  triggers, and feedback-loop rows
- WHEN `di-effect repo check governance agent-harness-status` renders the human-readable report
- THEN the human-readable report MUST include external mechanism coverage rows with their external
  reference ids and repo projection refs
- AND it MUST include review trigger required actions
- AND it MUST include feedback-loop failure and implementation signals
- AND the rendering MUST remain derived from the report payload without changing JSON schema version

#### Scenario: status report projects harness context proof rows

- GIVEN the harness surface map contains conversation constraints, completeness tests, and coverage
  findings
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include `conversation_constraints`, `completeness_tests`, and
  `coverage_findings` rows
- AND the JSON report summary MUST include conversation constraint, completeness test, and coverage
  finding counts
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST include the context, completeness, and coverage rows
- AND the rendering MUST remain derived from the report payload without mutating runtime state

#### Scenario: status report projects surface family boundaries

- GIVEN the harness surface map contains surface family rows with role, gap, and `must_not_own`
  boundaries
- WHEN the read-only harness status report is built
- THEN each JSON `surface_families` row MUST include `role`, `gap`, and `must_not_own`
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST include surface boundary rows with the surface role and
  negative authority boundary
- AND the rendering MUST remain derived from the report payload without mutating runtime state

#### Scenario: human status report renders authority and maintenance posture

- GIVEN the read-only harness status report contains authority refs and maintenance question rows
- WHEN `di-effect repo check governance agent-harness-status` renders the human-readable report
- THEN the human-readable report MUST include authority refs from the report payload
- AND it MUST include maintenance question status, owner surface, decision surface, and rationale
  rows
- AND decided or deferred maintenance question rows MUST expose their optional decision date,
  revisit trigger, and proof refs when present
- AND the rendering MUST remain derived from the report payload without changing JSON schema version

#### Scenario: human status report renders external reference model evidence

- GIVEN the read-only harness status report contains external reference model rows
- WHEN `di-effect repo check governance agent-harness-status` renders the human-readable report
- THEN the human-readable report MUST include the external reference ids, observed dates, observed
  patterns, and repository decisions from the report payload
- AND it MUST include the bounded mechanism facets and repo projection refs for each external
  reference
- AND the rendering MUST remain derived from the report payload without changing JSON schema version
- AND it MUST NOT promote external reference models into repository authority

#### Scenario: human status report renders the full residue ledger

- GIVEN the read-only harness status report contains residue status rows
- WHEN `di-effect repo check governance agent-harness-status` renders the human-readable report
- THEN the human-readable report MUST include every residue row id, status, owner surface, summary,
  and source finding ids from the report payload
- AND it MUST expose optional proof refs, next action, or rationale when present
- AND the rendering MUST remain derived from the report payload without changing JSON schema version
- AND the human report MUST NOT hide accepted or closed residue rows when no open residue remains

#### Scenario: status report projects Tao chain context

- GIVEN the harness surface map contains a `tao_chain`
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include the Tao chain from the source map
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST render the Tao chain
- AND the rendering MUST remain derived from the report payload without mutating runtime state

#### Scenario: status report projects harness thesis and freshness

- GIVEN the harness surface map contains a thesis and `last_updated` date
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include the thesis and map update date from the source map
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST render the thesis and map update date
- AND the rendering MUST remain derived from the report payload without mutating runtime state

#### Scenario: status report projects context proof refs

- GIVEN the harness surface map contains completeness-test and coverage-finding proof refs
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include those proof refs on completeness-test and coverage-finding rows
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST render those proof refs with the context rows
- AND the rendering MUST remain derived from the report payload without mutating runtime state

#### Scenario: status report schema assertions stay current

- GIVEN the formal `agent-surface-contracts` specification contains agent harness status-report
  schema-version assertions
- WHEN the status-report implementation publishes a new schema version
- THEN every formal status-report schema-version assertion MUST name the current implementation
  schema version
- AND stale older schema-version assertions MUST fail focused governance tests before closeout

#### Scenario: status report projects conversation proof refs

- GIVEN the harness surface map contains conversation-constraint proof refs
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include those proof refs on conversation-constraint rows
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST render those proof refs with the conversation rows
- AND the rendering MUST remain derived from the report payload without mutating runtime state

#### Scenario: status report projects review trigger feedback-loop refs

- GIVEN the harness surface map includes valid review triggers
- WHEN `di-effect repo check governance agent-harness-status --json` builds the report
- THEN the JSON report MUST project review trigger feedback-loop refs
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST render review trigger feedback-loop refs

#### Scenario: status report projects deferred maintenance-question trigger refs

- GIVEN the harness surface map includes deferred maintenance questions
- WHEN the read-only harness status report is built
- THEN deferred maintenance question rows MUST project `review_trigger_refs`
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST render deferred review-trigger refs

### Requirement: Agent Harness Maintenance Posture Stays Machine-Readable

Agent-facing harness maintenance posture MUST keep unresolved design questions, deferred design
questions, and review triggers machine-readable instead of leaving future harness work as prose-only
notes.

#### Scenario: harness map carries maintenance questions

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN the map MUST include required `maintenance_questions` rows
- AND each maintenance question row MUST carry non-empty question, status, decision surface, and
  rationale text
- AND the analysis dossier MUST retain matching `Open Questions` and `Review Triggers` sections
- AND maintenance questions MUST NOT change the residue status counts

#### Scenario: harness map carries review triggers

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN the map MUST include required `review_triggers` rows
- AND each review trigger row MUST carry non-empty trigger and required action text
- AND each review trigger row MUST name an owner surface declared by `surface_families`
- AND each review trigger row MUST carry non-empty `feedback_loop_refs`
- AND each review trigger feedback-loop ref MUST reference a declared `feedback_loops` row
- AND each review trigger row MUST carry repository-local `proof_refs`
- AND review trigger proof refs MUST obey repository artifact and Markdown-anchor validation
- AND review triggers MUST NOT create runtime state or automatic repository mutation

#### Scenario: status report projects maintenance posture

- GIVEN the harness surface map includes valid maintenance questions and review triggers
- WHEN `di-effect repo check governance agent-harness-status --json` builds the report
- THEN the JSON report MUST include maintenance question and review trigger counts
- AND it MUST project maintenance question and review trigger rows
- AND it MUST project review trigger owner surfaces, feedback-loop refs, and proof refs
- AND valid maintenance posture MUST NOT change a `closed` residue report into `open_residue`

#### Scenario: harness map carries governed maintenance questions

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN the map MUST include required `maintenance_questions` rows
- AND each maintenance question row MUST carry non-empty question, decision surface, and rationale
  text
- AND each maintenance question row MUST carry a governed status, owner surface, opened date, and
  review cadence
- AND each maintenance question owner surface MUST reference a declared surface family
- AND each maintenance question opened date MUST use `YYYY-MM-DD` and MUST NOT be after
  `last_updated`
- AND each maintenance question status and review cadence MUST use bounded values
- AND each decided maintenance question MUST carry a decision date and repository proof refs
- AND each decided maintenance question decision date MUST NOT be before its opened date
- AND each decided maintenance question proof ref MUST reference a repository artifact
- AND the analysis dossier MUST retain matching `Open Questions` and `Review Triggers` sections
- AND maintenance questions MUST NOT change the residue status counts

#### Scenario: status report projects maintenance-question queue posture

- GIVEN the harness surface map includes valid maintenance questions and review triggers
- WHEN `di-effect repo check governance agent-harness-status --json` builds the report
- THEN the JSON report MUST include maintenance question, unresolved maintenance question, decided
  maintenance question, deferred maintenance question, and review trigger counts
- AND it MUST project maintenance question owner surface, opened date, and review cadence fields
- AND it MUST project decision date and proof refs for decided maintenance questions
- AND it MUST project maintenance question and review trigger rows
- AND it MUST project review trigger owner surfaces, feedback-loop refs, and proof refs
- AND the human-readable status report MUST include the unresolved question count
- AND the human-readable status report MUST include the decided question count
- AND the human-readable status report MUST include the deferred question count
- AND valid maintenance posture MUST NOT change a `closed` residue report into `open_residue`

#### Scenario: harness map carries governed deferred maintenance questions

- GIVEN a maintenance question is marked `deferred`
- WHEN the agent harness map checker validates the map
- THEN the deferred row MUST carry a non-empty `revisit_trigger`
- AND the deferred row MUST carry non-empty `review_trigger_refs`
- AND each deferred review-trigger ref MUST reference a declared `review_triggers` row
- AND the deferred row MUST carry repository-local `proof_refs`
- AND each deferred proof ref MUST reference a repository artifact
- AND deferred rows MUST NOT require a decision date
- AND deferred rows MUST NOT reduce residue status counts

#### Scenario: status report projects deferred maintenance-question posture

- GIVEN the harness surface map includes deferred maintenance questions
- WHEN the read-only harness status report is built
- THEN the JSON summary MUST include `deferred_maintenance_question_count`
- AND deferred maintenance question rows MUST project `revisit_trigger`
- AND deferred maintenance question rows MUST project `review_trigger_refs`
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST include the deferred question count
- AND the human-readable status report MUST render deferred review-trigger refs

#### Scenario: harness map carries routed review triggers

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN each review trigger row MUST carry non-empty trigger and required action text
- AND each review trigger row MUST name an owner surface declared by `surface_families`
- AND each review trigger row MUST carry non-empty `feedback_loop_refs`
- AND each review trigger feedback-loop ref MUST reference a declared `feedback_loops` row
- AND each review trigger row MUST carry repository-local `proof_refs`
- AND review trigger proof refs MUST obey repository artifact and Markdown-anchor validation
- AND review triggers MUST NOT create runtime state or automatic repository mutation

#### Scenario: harness review triggers bind to feedback loops

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries review trigger rows
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN each review trigger row MUST carry non-empty `feedback_loop_refs`
- AND each review trigger feedback-loop ref MUST reference a declared `feedback_loops` row
- AND feedback-loop refs MUST NOT create a second lifecycle authority beside OpenSpec or Tao

#### Scenario: status report projects review trigger routing proof

- GIVEN the harness surface map includes valid review triggers
- WHEN `di-effect repo check governance agent-harness-status --json` builds the report
- THEN the JSON report MUST project review trigger owner surfaces, feedback-loop refs, and proof
  refs
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST render review trigger owner surfaces, feedback-loop
  refs, and proof refs
- AND valid maintenance posture MUST NOT change a `closed` residue report into `open_residue`

#### Scenario: harness map carries dirty handoff worktree review trigger

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN the map MUST include the `dirty-handoff-worktree-residue` review trigger row
- AND that row MUST route to the `task-worktrees` owner surface
- AND that row MUST carry repository-local proof refs
- AND the trigger MUST NOT inspect, mutate, or delete unrelated task worktrees

#### Scenario: changed harness surfaces require review trigger handling evidence

- GIVEN changed-scope governance includes paths that match
  `docs/_meta/agent_harness_surface_map.json` `surface_families[*].canonical_paths`
- WHEN `di-effect repo check governance agent-harness-trigger-applicability` validates the changed
  scope
- THEN the check MUST fail unless the changed scope includes review-trigger handling evidence
- AND updating `docs/_meta/agent_harness_surface_map.json` MUST count as handling evidence
- AND archived OpenSpec rationale under `openspec/changes/archive/` MUST count as handling evidence
- AND `var/**` runtime paths MUST NOT create a trigger-applicability requirement
- AND the check MUST NOT mutate repository state or create a second lifecycle authority

#### Scenario: trigger applicability CLI uses canonical changed-scope runtime

- GIVEN `di-effect repo check governance agent-harness-trigger-applicability` resolves changed-scope
  CLI arguments
- WHEN the runtime changed-scope parser module is renamed or narrowed
- THEN the harness CLI MUST import the canonical changed-scope runtime parser directly
- AND it MUST NOT retain removed runtime-support import aliases

### Requirement: Agent Harness Feedback Loops Stay Test-First

Agent-facing harness maps and derived status reports MUST preserve a machine-readable test-first
feedback loop for behavior-changing harness work without creating a new lifecycle authority.

#### Scenario: doctor validates test-first feedback loop rows

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the map MUST include required `feedback_loops` rows
- AND the map MUST include the `test-first-feedback-loop` row
- AND each feedback-loop row MUST carry non-empty intent, failure signal, implementation response,
  refactor signal, and repository proof refs
- AND the doctor MUST fail when the required feedback loop is missing or underspecified

#### Scenario: status report projects feedback-loop posture

- GIVEN the harness surface map includes valid feedback-loop rows
- WHEN `di-effect repo check governance agent-harness-status --json` builds the report
- THEN the JSON report summary MUST include `feedback_loop_count`
- AND the JSON report MUST project feedback-loop rows without mutating runtime state
- AND the human-readable status report MUST include the feedback-loop count

#### Scenario: feedback loop does not replace OpenSpec lifecycle

- GIVEN a harness behavior change declares a test-first feedback loop
- WHEN the task is implemented and closed out
- THEN the work MUST still use the existing OpenSpec change lifecycle when repository behavior
  contracts change
- AND the feedback loop MUST remain proof-lane posture rather than a parallel task authority

### Requirement: Terminal Artifact Envelopes Carry Bounded Agent Context

Terminal agent-facing artifacts MUST publish a bounded artifact envelope and source map before they
are used as handoff, proof, or framework-admission context.

#### Scenario: terminal artifact envelope preserves refs without payload expansion

- GIVEN a terminal implementation slice publishes a workcell, handoff packet, framework membrane
  packet, native hot-path proof pack, carrier publication, or semantic graph projection
- WHEN the slice exposes that artifact for agent or proof consumption
- THEN the artifact MUST include a repo-owned envelope id, artifact kind, owner refs, subject refs,
  source refs, derived artifact refs, proof refs, evidence refs, Chronicle refs, and token-budget
  note
- AND the envelope MUST include a source map that links source refs to derived refs
- AND the envelope MUST NOT embed large logs, generated provider payloads, row samples, array
  chunks, or hidden provider session state as semantic context

#### Scenario: terminal artifact envelope remains provider-neutral

- GIVEN a subsequent implementation slice lowers an envelope into Pants, Dagger, Rust, Arrow,
  Parquet, Zarr, Icechunk, SeaTunnel, DolphinDB, or another target-design provider
- WHEN the provider payload is generated
- THEN the provider payload MUST remain recoverable from repo-owned source refs, source-map refs,
  contracts, proof refs, evidence refs, and Chronicle refs
- AND the provider payload MUST NOT become semantic authority

#### Scenario: native hot-path proof pack carries bounded evidence refs

- GIVEN a terminal native hot-path proof pack records local PoC evidence, carrier decisions,
  benchmark observations, and a publication-contract boundary
- WHEN the proof pack is exposed for agent or proof consumption
- THEN it MUST include a terminal artifact envelope with owner refs, subject refs, artifact refs,
  proof refs, evidence refs, Chronicle refs, source refs, derived refs, and a token-budget note
- AND the envelope MUST identify local PoC evidence as bounded refs rather than embedded JSON,
  benchmark logs, row samples, array chunks, provider payloads, or hidden provider session state
- AND the proof pack MUST remain provider-neutral when a separate implementation slice lowers it
  into Rust, Arrow, Zarr, Icechunk, Pants, Dagger, or another target-design provider

### Requirement: Terminal Subject Cards Carry Bounded Agent Context

Terminal architecture MUST expose BP-034 subject cards as machine-readable contract records for
bounded human and agent navigation. Each card MUST bind one subject to its kind, rail, owner
package, owner surface, contract refs, allowed root refs, IR-family refs, artifact refs, proof
closure refs, proof command refs, evidence refs, Chronicle refs, forbidden context refs, token
budget note, and support-claim facts.

#### Scenario: terminal subject cards cover BP-034 agentic surfaces

- GIVEN terminal architecture contract records are built
- WHEN subject-card rows are validated
- THEN the row set MUST include package, docs, dataset, feature, model, backtest, service, and
  hot-projection subjects
- AND every row MUST name its subject id, subject kind, rail, owner package, and owner surface
- AND every row MUST include contract refs, allowed root refs, IR-family refs, artifact refs, proof
  closure refs, proof command refs, evidence refs, Chronicle refs, forbidden context refs, token
  budget note, and support claim facts

#### Scenario: shared subject-card record validates reusable navigation facts

- GIVEN terminal architecture, capsules, proof lanes, or semantic graph projections publish subject
  cards
- WHEN a subject-card row is projected or validated
- THEN the row MUST use the shared subject-card contract record
- AND duplicate subject ids, missing required subject ids, missing required subject kinds,
  unsupported rails, unsupported subject kinds, empty owner facts, empty contract refs, empty
  allowed root refs, empty proof refs, empty evidence refs, empty forbidden context refs, or
  unsupported support claim MUST fail validation

#### Scenario: subject cards stay below semantic and runtime authority

- GIVEN a subject card references owner surfaces, proof commands, provider-adjacent roots, or
  capability artifacts
- WHEN a human, agent, capsule, proof lane, or semantic graph projection consumes the card
- THEN the card MAY guide bounded context loading and proof selection
- AND the card MUST NOT scan the repository, execute proofs, generate provider payloads, activate
  target-design frameworks, or become Chronicle truth
- AND subject cards MUST NOT be treated as evidence that the represented subject has migrated to
  terminal implementation style

### Requirement: Terminal Agent Capsule Projects Bounded Contract Context

The terminal architecture MUST expose a bounded agent capsule projection over the existing terminal
architecture contract. The capsule MUST preserve terminal flow, support-claim boundaries, subject
cards, IR family summaries, framework role membranes, first style pilots, and native hot-path
proof-pack summaries without becoming a new semantic authority.

#### Scenario: capsule validates against terminal contract rows

- GIVEN terminal architecture contract records are built
- WHEN the terminal agent capsule is projected and validated
- THEN the capsule MUST declare a terminal-agent-capsule schema version, capsule id, contract id,
  target-agent support claim, and target-contract support claim
- AND the capsule MUST preserve the terminal public flow and implementation flow
- AND the capsule MUST include synchronized counts for subject cards, IR families, role membranes,
  style pilots, data-platform roles, and hot-path proof packs
- AND capsule count validation MUST use a typed mapping lookup that remains valid under static type
  gates
- AND count drift between the capsule and projected rows MUST fail validation

#### Scenario: capsule stays token-bounded for agents

- GIVEN an agent consumes the terminal agent capsule
- WHEN it selects context for terminal architecture, framework membrane, style migration, data
  platform, or hot-path work
- THEN it MAY use owner surfaces, allowed roots, proof commands, role membrane ids, deletion tests,
  style pilot refs, and proof-pack carrier decisions to choose bounded context
- AND it MUST NOT treat the capsule as a provider registry, repository scanner, generated provider
  payload, Chronicle fact, or current-support claim
- AND it MUST NOT require loading benchmark logs, row samples, array chunks, provider session state,
  or full terminal blueprints before selecting the first context slice

### Requirement: Agent Manifest Exposes Machine Documentation

Agent-facing manifests MUST expose registered machine documents and sidecar-described machine
surfaces so agents can discover contracts without prose search.

#### Scenario: sidecar machine docs enter the manifest

- GIVEN a tracked machine document has a sibling `.meta.toml` declaring `doc_type` and `schema_ref`
- WHEN `docs/_meta/agent_manifest.json` is generated
- THEN the machine document MUST appear in `machine_docs`
- AND the entry MUST include path, meta path, doc type, schema ref, existence, and available
  authority metadata
- AND unresolved subject identity MUST be explicit rather than silently omitted

#### Scenario: policy and capability machine docs enter the manifest

- GIVEN tracked policy TOML, MCP TOML, docs metadata TOML, or OpenSpec capability TOML files exist
- WHEN the agent manifest is generated
- THEN matching machine documents SHOULD appear in `machine_docs`
- AND generated manifest rows MUST identify whether they were discovered from registry metadata,
  sidecar metadata, stable paths, or known machine-document globs

### Requirement: Agent Queries Prefer Subject Closure Facts

Agent-facing MCP lookups MUST prefer structured subject closure facts before falling back to
Markdown search.

#### Scenario: subject closure MCP tools read generated facts

- GIVEN `docs/_meta/fact_ledger.json` contains `subject_closures`
- WHEN an agent asks for subject, authority, proof, or context facts
- THEN MCP tools MUST read from the generated ledger
- AND the tools MUST NOT compute a parallel authority model from prose
- AND free-text SSOT search MAY remain available only as a fallback

[guide-guidelines-entrypoint]: ../../../rules/guidelines.md
[guide-guidelines-index]: ../../../rules/guidelines/README.md
[guide-guidelines-reference-index]: ../../../rules/guidelines/reference/README.md
