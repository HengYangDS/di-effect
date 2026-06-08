# Taxonomy Governance Specification

---

## Purpose

OpenSpec capability topology, routing, split and merge rules, explicit boundary distinctions, and
how live ownership stays MECE.

---

## Requirements

### Requirement: Live Capability Ownership Maps Directly To Live Spec Paths

The repository OpenSpec taxonomy MUST keep one direct normative owner per live capability by mapping
each live capability to exactly one live `openspec/specs/<capability>/spec.md` file and by treating
any broader concern groupings or support profiles as derived routing or navigation aids only.

#### Scenario: Live capability owner is direct

- GIVEN a maintainer inspects a live OpenSpec requirement
- WHEN they determine its normative owner
- THEN the owner MUST be the live capability named by the containing
  `openspec/specs/<capability>/spec.md` path
- AND the repository MUST NOT require a second normative owner layer such as `Sub-capability`

#### Scenario: Navigation groups and profiles do not become ownership truth

- GIVEN the repository groups capabilities for navigation or publishes local capability profiles
- WHEN those groups or profiles are rendered in documentation or evidence
- THEN they MUST remain derived routing or navigation aids only
- AND they MUST NOT override or supplement direct live capability ownership

#### Scenario: Work spans multiple independent capability invariants

- GIVEN a proposed work item changes requirements with more than one independent live capability
  invariant
- WHEN those requirements are classified
- THEN the work MUST be split into separate changes or separately classified change units before
  implementation
- AND the proposal MUST NOT collapse the work into one ambiguous owner

### Requirement: Capability Topology Changes Require Explicit Promotion Evidence

The repository MUST introduce a new live capability only when no existing live capability can own
the invariant cleanly and the proposal records the new invariant and reason explicitly.

#### Scenario: New top-level capability is introduced

- GIVEN a contributor proposes a new live capability
- WHEN the proposal is authored
- THEN the proposal MUST list that capability under `### New Capabilities`
- AND the capability bullet MUST include `primary invariant=<...>` and `reason=<...>` metadata
- AND the change MUST include `specs/<capability>/spec.md` plus `design.md`

#### Scenario: Facet-only variation does not justify a new capability

- GIVEN a maintainer evaluates work that changes lifecycle, surface, execution, consumer, or
  authority context without changing the owner object or primary invariant
- WHEN they classify the work
- THEN the work MUST stay within the existing capability plus dynamic facet context
- AND the repository MUST NOT require a new capability for facet-only variation

### Requirement: Capability Boundary Distinctions Stay Explicit

The repository OpenSpec taxonomy MUST keep neighboring capabilities separable through
capability-local owner tuples and routing questions instead of an exhaustive reciprocal boundary
matrix.

#### Scenario: Owner tuple stays unique

- GIVEN the repository publishes capability-local profiles
- WHEN maintainers inspect the live topology
- THEN each live capability MUST declare a nonblank `family`, `owner_object`, and
  `primary_invariant`
- AND the resulting owner tuple MUST remain unique across the live capability set

#### Scenario: Routing guidance stays capability-local and lightweight

- GIVEN a capability-local profile publishes routing guidance
- WHEN maintainers inspect neighboring capabilities under dynamic scenarios
- THEN the profile MUST provide a routing question that helps confirm the owner
- AND the repository MUST NOT require every neighboring capability pair to publish reciprocal
  distinction rules

#### Scenario: Boundary guidance does not replace ownership

- GIVEN the repository aggregates capability-local routing guidance
- WHEN maintainers inspect a live requirement
- THEN the containing `openspec/specs/<capability>/spec.md` path MUST remain the normative owner
- AND the aggregated guidance MUST clarify routing criteria instead of becoming a second owner layer

### Requirement: Dynamic Routing Facets Stay Orthogonal To Ownership

The repository OpenSpec taxonomy MUST keep dynamic routing context orthogonal to direct capability
ownership by requiring policy-covered machine-validated facet metadata on active change-routing
entries without changing the one live capability owner.

#### Scenario: Ownership remains single-valued when facets are present

- GIVEN a change proposal routes work to one live capability
- WHEN the proposal also includes dynamic facet metadata
- THEN the facet metadata MUST remain additive classification context
- AND the live owner MUST still resolve to exactly one capability

#### Scenario: Facet registry governs dynamic metadata

- GIVEN the repository publishes a tracked dynamic facet registry
- WHEN an active proposal includes `facet:<axis>=<value>` metadata on a capability bullet
- THEN each axis and value MUST resolve through the tracked registry
- AND archived omitted facet metadata MUST remain valid for backward compatibility

### Requirement: Historical Route Interpretation Stays Derived

The repository OpenSpec taxonomy MUST keep archived route interpretation explicitly derived and
separate from live ownership.

#### Scenario: Archived noncanonical history stays unresolved

- GIVEN an archived proposal contains a capability label or facet encoding that is no longer
  canonical
- WHEN repository routing evidence interprets that history
- THEN the repository MUST preserve the authored history as derived evidence
- AND the repository MUST NOT rewrite archived proposal text to current live capability labels

#### Scenario: Ambiguous or demo-only historical routing stays explicit

- GIVEN archived route history cannot map cleanly to one live capability or is classified as
  demo-only evidence
- WHEN maintainers review routing history
- THEN the report MUST classify the entry explicitly as ambiguous or out-of-taxonomy
- AND the repository MUST NOT force a false live owner just to improve coverage counts

### Requirement: Taxonomy Health Uses Derived Review Signals

The repository OpenSpec taxonomy MUST publish derived topology-health signals so maintainers can
review whether the live capability set remains effective under dynamic change pressure without
automating split or merge decisions.

#### Scenario: Topology health distinguishes empty, emerging, and history-normalized coverage

- GIVEN the repository generates routing-signal evidence
- WHEN maintainers inspect topology health
- THEN the report MUST distinguish live capabilities with no history, active-only history, and
  history-normalization-heavy coverage
- AND those signals MUST remain review inputs rather than automatic topology rewrites

### Requirement: Capability Profiles Stay Co-Located With Live Owners

Repository OpenSpec taxonomy metadata MUST live beside each live capability owner through one
`openspec/specs/<capability>/capability.toml` file rather than through a separate central capability
registry.

#### Scenario: Live capability publishes one local profile

- GIVEN a live capability exists at `openspec/specs/<capability>/spec.md`
- WHEN maintainers inspect the tracked topology metadata for that capability
- THEN the repository MUST provide exactly one sibling `capability.toml` file
- AND that file MUST remain support metadata rather than a second normative owner

#### Scenario: Central registry is not canonical truth

- GIVEN repository tooling needs family, owner tuple, routing question, or facet hints for a live
  capability
- WHEN it resolves capability topology metadata
- THEN it MUST aggregate the metadata from capability-local profiles
- AND a central registry file MUST NOT be required as the canonical source of that data

### Requirement: Proposal Subject And Reuse Kernel Stays Explicit

The repository OpenSpec taxonomy MUST require every active proposal capability bullet to declare a
stable `subject=` and an explicit `reuse=` decision so ownership and compaction intent stay
frontloaded before implementation.

#### Scenario: active proposal declares subject and reuse metadata

- GIVEN a contributor authors an active proposal capability bullet
- WHEN repo-local proposal validation or workflow preflight evaluates that bullet
- THEN the bullet MUST include nonblank `subject=` metadata
- AND the bullet MUST include `reuse=` metadata with one of `reuse`, `extend`, `extract`, or `new`

#### Scenario: one active subject stays single-owner and single-change

- GIVEN active proposals exist in the current workspace
- WHEN routing governance evaluates normalized subject metadata
- THEN one active subject MUST NOT resolve to multiple owner surfaces inside one active change
- AND the same active subject MUST NOT appear in multiple active changes at the same time

### Requirement: Canonical Subject Owners Stay Singular Across Code And Docs

The repository MUST keep one canonical owner surface per subject across package and documentation
topology, and repeated helpers or repeated explanation surfaces MUST converge or retire before new
owners are introduced.

#### Scenario: constitutional subject converges on one source text

- GIVEN repository constitutional meaning is being updated
- WHEN maintainers decide where that meaning lives
- THEN one canonical source text MUST own the constitutional subject
- AND parallel constitutional files MUST be merged or retired instead of remaining co-equal

#### Scenario: repeated helper or prose surfaces force convergence before a new owner appears

- GIVEN maintainers detect repeated helper implementations or repeated explanation docs for the same
  subject
- WHEN they prepare the next convergence slice
- THEN they MUST choose reuse, extraction, or retirement before adding another owner surface
- AND the repository MUST NOT accept a new parallel owner just because the old topology is
  inconvenient

#### Scenario: SSOT labels name the governed truth subject

- GIVEN active repository docs, metadata, or tests use the SSOT principle
- WHEN they introduce headings, labels, ids, or aliases derived from SSOT
- THEN SSOT MUST continue to mean "Single Source of Truth"
- AND any `SSOT-*` or SSOT-derived label MUST name the concrete truth subject it governs
- AND generic SSOT labels MUST NOT be used as broad authority markers when a more precise owner,
  registry, projection, or evidence name is available

#### Scenario: source-of-truth claims identify one owner surface

- GIVEN active repository prose asserts that a surface is a source of truth, canonical truth, or
  authority for a subject
- WHEN taxonomy governance evaluates the claim
- THEN the prose MUST identify the concrete subject and owner surface or generated projection
- AND the claim MUST NOT imply repo-wide authority outside that named scope

### Requirement: Design-Prep Central Capability Registry Residue Stays Evidence-Only

Tracked design-prep resolution decisions MUST reject retained central capability-registry variants
when live capability metadata is owned by capability-local profiles.

#### Scenario: central capability registry alias residue is rejected

- GIVEN the live OpenSpec taxonomy owns capability profile metadata through
  `openspec/specs/<capability>/capability.toml`
- AND a retained design-prep central capability registry variant adds alias fields outside that live
  owner surface
- WHEN tracked exact-path resolutions classify the retained central registry variant with decision
  `rejected`
- THEN terminal accounting MUST convert that path to `closed_rejected`
- AND tooling MUST continue to aggregate live topology metadata from capability-local profiles

### Requirement: Capability Taxonomy Avoids Placeholder Current Truth

Live taxonomy projections MUST avoid stale placeholder purpose text and weak routing boundaries.

#### Scenario: live capability purpose is current truth

- GIVEN a live capability appears in `openspec/specs/README.md`
- WHEN its purpose is rendered from `openspec/specs/<capability>/spec.md`
- THEN the purpose MUST describe current behavior rather than a historical archive placeholder
- AND placeholder text such as `TBD` MUST be treated as taxonomy debt

#### Scenario: routing metadata clarifies owner boundaries

- GIVEN a capability profile publishes a routing question
- WHEN an agent chooses an OpenSpec owner for a change
- THEN the routing question and primary invariant SHOULD distinguish the owner from neighboring
  capabilities in the same family
- AND facet metadata MUST remain dynamic context rather than a second owner layer

#### Scenario: support and backend boundary facets stay dynamic

- GIVEN a live capability must distinguish current LTS support from target design or deferred
  post-LTS material
- OR it must distinguish repo-owned semantic artifacts from adapter projections and external runtime
  ownership
- WHEN capability-local metadata publishes these distinctions
- THEN the metadata MUST use tracked dynamic facet axes rather than creating a second capability
  owner layer

### Requirement: Taxonomy Coordinates Stay Derived From Live Owners

OpenSpec taxonomy projections MUST classify work through coordinate axes without creating a second
capability owner layer.

#### Scenario: taxonomy coordinate model is published

- GIVEN the live OpenSpec taxonomy overview is rendered
- WHEN it publishes topology and routing context
- THEN it MUST include the coordinate axes `subject_kind`, `rail`, `lifecycle_stage`, and
  `evidence_state`
- AND those axes MUST be described as derived classification, not canonical ownership

#### Scenario: coordinates do not override owner surfaces

- GIVEN a subject closure row carries taxonomy coordinates
- WHEN an agent resolves the normative owner
- THEN the live spec path and capability-local profile MUST remain owner truth
- AND coordinate values MUST only help route, compact, and review the transition

#### Scenario: iteration mechanism taxonomy separates current and deferred work

- GIVEN an execution capsule reports governance, capability, proof, coordination, and design-prep
  subjects
- WHEN taxonomy coordinates are rendered for agentic continuation
- THEN current-LTS iteration mechanisms MUST use coordinates that identify their rail, lifecycle
  stage, and evidence state
- AND OpenSpec version upgrades, target backend execution, and deferred post-LTS design-prep packs
  MUST remain separate deferred coordinates rather than current implementation claims

### Requirement: Facet Pressure Remains Derived Review Evidence

The repository OpenSpec taxonomy MUST treat valid facet pressure that falls outside a capability
profile as derived review evidence rather than as ownership truth or an automatic topology rewrite.

#### Scenario: valid facet pressure does not create a new owner

- GIVEN routing-signal evidence finds a valid facet axis or value used with a live capability
- AND that axis or value is not declared in the capability-local profile
- WHEN maintainers inspect topology health
- THEN the evidence MUST be reported as facet pressure for review
- AND the live `openspec/specs/<capability>/spec.md` path MUST remain the normative owner

#### Scenario: repeated pressure guides profile or registry repair

- GIVEN the same valid facet pressure appears repeatedly across proposal history
- WHEN maintainers evaluate a repair
- THEN they MUST decide whether to update the capability-local profile, update the facet registry,
  or leave the pressure as historical evidence
- AND they MUST NOT split a capability unless the owner object, primary invariant, or authoritative
  semantic layer changes

### Requirement: Profile Repair Candidates Preserve Direct Owners

The repository OpenSpec taxonomy MUST treat profile repair candidates as derived maintenance
guidance over live capability owners, capability-local profiles, and the dynamic facet registry.

#### Scenario: repair candidates do not create facet owners

- GIVEN routing-signal evidence recommends reviewing a decision axis, recommended facet value, or
  unused registry axis
- WHEN maintainers evaluate the candidate
- THEN the live `openspec/specs/<capability>/spec.md` path MUST remain the normative capability
  owner
- AND the candidate MUST NOT imply a facet-owned capability split

#### Scenario: profile repair decisions keep SSOT boundaries

- GIVEN repeated profile pressure suggests a maintenance change
- WHEN maintainers choose a repair
- THEN capability-local routing metadata MUST be updated only in the affected
  `openspec/specs/<capability>/capability.toml`
- AND dynamic facet axis/value changes MUST be updated only in the tracked facet registry

### Requirement: Profile Repair Runbook Preserves SSOT Boundaries

The repository OpenSpec taxonomy MUST document the SSOT boundaries and maintenance workflow for
capability owners, capability-local profiles, the dynamic facet registry, routing evidence, and
profile repair candidates.

#### Scenario: runbook separates facts from projections

- GIVEN maintainers inspect profile repair output
- WHEN the runbook describes OpenSpec topology repair
- THEN it MUST identify live capability specs, capability-local profiles, and the dynamic facet
  registry as the only mutable SSOT locations
- AND it MUST identify routing signals and profile repair plans as derived review projections

#### Scenario: repair decisions require explicit OpenSpec changes

- GIVEN a profile repair candidate suggests a capability profile or facet registry update
- WHEN maintainers choose to apply the repair
- THEN the runbook MUST require an explicit OpenSpec change for the mutation
- AND it MUST NOT permit direct automatic edits from the repair plan

### Requirement: SDD Control Plane Audit Preserves Boundary Classes

The repository OpenSpec taxonomy MUST classify SDD control-plane surfaces by boundary role so
maintainers can audit SSOT, projection, validation gate, and residue responsibilities without
creating a second owner registry.

#### Scenario: audit classifies mutable truth separately from projections

- GIVEN maintainers audit the OpenSpec SDD control plane
- WHEN they classify live specs, capability-local profiles, dynamic facet policy, active changes,
  archive history, rendered taxonomy, routing signals, and profile-repair plans
- THEN live specs, capability-local profiles, dynamic facet policy, active changes, and archive
  history MUST be classified as distinct mutable truth surfaces
- AND rendered taxonomy, routing signals, and profile-repair plans MUST be classified as derived
  projections rather than mutable owner truth

#### Scenario: audit keeps validation gates separate from truth surfaces

- GIVEN OpenSpec validation commands enforce change completeness, spec deltas, live-spec scope,
  capability profiles, taxonomy synchronization, artifact paths, official validation, and archive
  layout
- WHEN maintainers audit SDD control-plane coverage
- THEN those commands MUST be classified as validation gates over SSOT or projection surfaces
- AND the gates MUST NOT become additional places to define capability ownership, facet policy, or
  lifecycle truth

#### Scenario: audit residuals stay review evidence

- GIVEN an SDD control-plane audit identifies archived invalid facets, no-history capabilities,
  stale projections, or dirty workspace residue
- WHEN maintainers choose remediation
- THEN the residual MUST remain review evidence until an explicit OpenSpec change mutates the
  affected SSOT
- AND the audit MUST NOT rewrite archives, live specs, profiles, or the dynamic facet registry
  directly

#### Scenario: audit residuals publish bounded disposition channels

- GIVEN an SDD control-plane audit identifies archived invalid facets, no-history capabilities,
  stale projections, or dirty workspace residue
- WHEN the audit classifies those rows as residual review signals
- THEN the audit MUST distinguish retained archive evidence, routing review, projection
  regeneration, and lifecycle closeout as bounded disposition channels
- AND those disposition channels MUST NOT rewrite archives, live specs, profiles, generated
  projections, or the dynamic facet registry directly

### Requirement: Profile Repair Applies Confirmed Recommendation Gaps Locally

The repository OpenSpec taxonomy MUST repair confirmed high-history facet recommendation gaps in
capability-local profiles without introducing a central facet-to-capability ownership matrix.

#### Scenario: repeated recommendation pressure updates the local profile

- GIVEN profile-repair evidence identifies repeated historical use of a valid facet value for one
  live capability
- AND maintainers confirm the value is stable routing metadata for that capability
- WHEN the repair is applied
- THEN the value MUST be added to that capability's local `capability.toml`
- AND live capability ownership MUST remain anchored to the capability's `spec.md`

#### Scenario: profile repairs do not rewrite history

- GIVEN archived proposal metadata created the high-history recommendation pressure
- WHEN maintainers repair a capability profile
- THEN the archived proposal text MUST remain unchanged
- AND the repaired profile MUST serve as current routing metadata for future review

### Requirement: Repeated Profile Repairs Stay Capability Local

The repository OpenSpec taxonomy MUST repair confirmed repeated-history profile pressure in the
owning capability-local profile without changing live capability ownership or introducing central
facet ownership truth.

#### Scenario: repeated recommendation pressure updates recommended facets

- GIVEN profile-repair evidence identifies repeated archived use of a valid facet value for one live
  capability
- AND maintainers confirm the value preserves the capability owner object and primary invariant
- WHEN the repeated-history repair is applied
- THEN the value MUST be added to that capability's local `recommended_facets`
- AND the repaired profile MUST remain support metadata rather than normative ownership truth

#### Scenario: repeated axis pressure updates decision axes

- GIVEN profile-repair evidence identifies repeated archived use of a valid facet axis for one live
  capability
- AND maintainers confirm the axis is stable routing metadata for that capability
- WHEN the repeated-history repair is applied
- THEN the axis MUST be added to that capability's local `decision_axes`
- AND any recommended values for that axis MUST resolve through the tracked dynamic facet registry

#### Scenario: single-history pressure remains advisory

- GIVEN profile-repair evidence identifies only one archived use of a valid facet value or axis
- WHEN maintainers apply a repeated-history repair batch
- THEN that single-history pressure MAY remain in the advisory profile-repair queue
- AND it MUST NOT force an automatic profile mutation

### Requirement: Single-History Profile Repairs Require Semantic Acceptance

The repository OpenSpec taxonomy MUST treat single-history profile pressure as derived review
evidence until maintainers explicitly accept it against the live capability owner object, primary
invariant, routing question, and tracked facet vocabulary.

#### Scenario: accepted single-history recommendation pressure updates local profiles

- GIVEN profile-repair evidence identifies one archived use of a valid facet value for one live
  capability
- AND maintainers confirm the value is stable routing metadata for that capability
- WHEN the single-history repair is applied
- THEN the value MUST be added to that capability's local `recommended_facets`
- AND the repaired profile MUST remain support metadata rather than normative ownership truth

#### Scenario: accepted single-history axis pressure updates local profiles

- GIVEN profile-repair evidence identifies one archived use of a valid facet axis for one live
  capability
- AND maintainers confirm the axis preserves the capability owner object and primary invariant
- WHEN the single-history repair is applied
- THEN the axis MUST be added to that capability's local `decision_axes`
- AND any recommended values for that axis MUST resolve through the tracked dynamic facet registry

#### Scenario: single-history repair stays capability local

- GIVEN maintainers accept single-history profile pressure
- WHEN they update OpenSpec taxonomy metadata
- THEN the mutation MUST occur only in the affected capability-local `capability.toml` or tracked
  facet registry
- AND it MUST NOT introduce a central facet-capability ownership matrix

### Requirement: Routing Residuals Stay Separate From Repair Authority

The repository OpenSpec taxonomy MUST distinguish residual routing governance from mutable
capability ownership, capability-local profile repair, and dynamic facet registry repair.

#### Scenario: archived invalid facets are frozen diagnostics

- GIVEN archived proposal metadata uses a facet axis or value outside the tracked dynamic facet
  registry
- WHEN maintainers review routing residuals
- THEN the archived proposal text MUST remain unchanged
- AND the residual MUST be treated as diagnostic evidence against the live facet registry rather
  than as profile repair pressure

#### Scenario: no-history live capabilities are adoption signals

- GIVEN a live capability has a normative `openspec/specs/<capability>/spec.md`
- AND routing evidence finds no scanned proposal history for that capability
- WHEN maintainers review topology health
- THEN the capability MUST remain live unless an explicit OpenSpec lifecycle change removes it
- AND the no-history state MUST be treated as adoption or evidence coverage signal rather than an
  ownership failure

#### Scenario: residual governance cannot mutate SSOT directly

- GIVEN routing residuals identify invalid archived facets or no-history live capabilities
- WHEN maintainers choose a follow-up action
- THEN any mutation MUST occur through an explicit OpenSpec change against the affected SSOT
- AND routing artifacts MUST remain derived projections rather than mutable authority

### Requirement: Capability Profile Coverage Policy Stays In The Facet Registry

The repository OpenSpec taxonomy MUST keep minimum capability-profile facet coverage policy in the
tracked dynamic facet registry while preserving capability-local profiles as support metadata and
live spec paths as ownership truth.

#### Scenario: coverage policy references registered axes

- GIVEN `.config/tooling/repo/openspec_dynamic_facets.toml` declares capability-profile coverage
  policy
- WHEN maintainers update required coverage axes or authority axis groups
- THEN each referenced axis MUST resolve through the tracked dynamic facet registry
- AND the repository MUST NOT introduce a second central capability registry for coverage policy

#### Scenario: facet registry carries policy identity metadata

- GIVEN `.config/tooling/repo/openspec_dynamic_facets.toml` declares `[meta]` with policy identity
  metadata
- WHEN maintainers update dynamic facet policy version, status, or update date
- THEN that metadata MUST remain in the same tracked dynamic facet registry as the axis and coverage
  policy tables
- AND the repository MUST NOT introduce a second dynamic facet policy metadata registry

#### Scenario: authority coverage accepts equivalent authority dimensions

- GIVEN a capability profile must express authority coverage
- WHEN the tracked coverage policy declares an authority axis group
- THEN the profile MAY satisfy that group through any declared group member such as `authority`,
  `support_status`, or `backend_boundary`
- AND the policy MUST NOT force every capability to declare semantically irrelevant facet axes

#### Scenario: profile coverage remains support metadata

- GIVEN a capability-local profile declares required coverage axes and an authority coverage axis
- WHEN maintainers resolve the normative OpenSpec owner
- THEN `openspec/specs/<capability>/spec.md` MUST remain the owner truth
- AND the coverage metadata MUST remain routing and review support rather than a second owner layer

#### Scenario: coverage matrix derives from existing SSOT inputs

- GIVEN capability-profile coverage is evaluated
- WHEN repository tooling builds facet coverage evidence
- THEN the evidence MUST derive matrix rows from capability-local profiles and the tracked dynamic
  facet coverage policy
- AND each row MUST expose the capability, declared axes, recommended facet values, required-axis
  coverage, authority-axis coverage, and coverage gaps
- AND the matrix MUST NOT define capability ownership, facet ownership, or dynamic facet policy

#### Scenario: coverage policy naming stays surface-neutral

- GIVEN the tracked dynamic facet coverage policy is used by capability profiles and active
  proposals
- WHEN repository tooling documents or exposes the shared policy loader
- THEN it MUST use surface-neutral dynamic facet coverage terminology
- AND it MUST NOT describe the shared policy as profile-only authority

### Requirement: Active Proposal Facet Coverage Uses Registry Policy

The repository OpenSpec taxonomy MUST treat active proposal facet coverage as a projection of the
tracked dynamic facet coverage policy rather than as a separate SDD routing registry.

#### Scenario: proposal coverage policy has one SSOT

- GIVEN `.config/tooling/repo/openspec_dynamic_facets.toml` declares required coverage axes and
  authority axis groups
- WHEN active proposal validation evaluates dynamic facet coverage
- THEN it MUST use that tracked policy
- AND it MUST NOT introduce proposal-specific facet coverage rules elsewhere

#### Scenario: active proposal facets remain routing context

- GIVEN an active proposal capability bullet declares required dynamic facet coverage
- WHEN maintainers resolve the normative capability owner
- THEN the direct capability name and matching delta spec MUST remain the owner truth
- AND facet metadata MUST remain routing and review context rather than a second owner layer

#### Scenario: authoring surfaces project the coverage policy

- GIVEN an authoring surface or capability taxonomy routing README explains proposal capability
  bullet metadata
- WHEN it describes required dynamic facet coverage
- THEN it MUST project the tracked dynamic facet coverage policy
- AND it MUST NOT define a second proposal-specific facet registry
- AND regression coverage MUST verify the surface from the tracked policy rather than from
  hard-coded duplicate axis constants
- AND regression coverage MUST use the tracked policy path constant rather than a separate
  filename-only check

#### Scenario: schema and configuration surfaces stay projections

- GIVEN OpenSpec schema instructions or project configuration describe proposal facet coverage
- WHEN maintainers update active proposal facet coverage rules
- THEN those instructions MUST project the tracked dynamic facet coverage policy
- AND they MUST NOT define independent coverage axes or authority groups
- AND they MUST preserve the tracked authority coverage group as an at-least-one choice set rather
  than a single exact-one axis

### Requirement: Taxonomy Governance Specifications Stay Formatter-Stable

Taxonomy-governance specifications MUST remain in repository Markdown formatter output form so full
closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes taxonomy-governance spec structure

- GIVEN a live `taxonomy-governance` OpenSpec specification participates in full closure profile
  validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected taxonomy-governance specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `taxonomy-governance` OpenSpec
  delta before local closeout
