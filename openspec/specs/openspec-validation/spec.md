# Openspec Validation Specification

---

## Purpose

Repo-local OpenSpec validation, delta parsing, taxonomy overview sync, and routing evidence rules.

---

## Requirements

### Requirement: Repo OpenSpec Validation Tracks Direct Capability Semantics

Repository OpenSpec validation gates MUST enforce the official proposal-to-spec capability contract
and this repository's direct live capability model while enforcing repo-local facet validation and
active facet coverage policy.

#### Scenario: Proposal and delta folders stay in sync

- GIVEN an active change proposal lists new or modified capabilities
- WHEN `check_openspec_change_completeness` runs
- THEN each listed capability MUST have a matching delta spec folder when requirements change
- AND unexpected delta capability folders MUST fail the check

#### Scenario: Modified capability routes directly by live capability name

- GIVEN an active change proposal modifies an existing capability
- WHEN `check_openspec_change_completeness` validates the proposal
- THEN the capability bullet MUST name a live capability directly
- AND the active proposal MUST NOT use retired `via=` metadata to resolve the owner

#### Scenario: New capability requires design context

- GIVEN a proposal introduces a new live capability
- WHEN completeness validation runs
- THEN the change MUST include `design.md`
- AND missing design context MUST fail the check

#### Scenario: Live and delta specs stay layout-compliant

- GIVEN a live capability spec or change delta spec is validated
- WHEN `check_spec_deltas` evaluates the file
- THEN the file MUST satisfy the official spec layout rules for purpose, requirements, and scenarios
- AND supporting docs such as `design.md` MUST remain optional rather than acting as normative
  routing registries

#### Scenario: fast policy includes live-spec scope and scenario guard

- GIVEN the fast policy governance slice is assembled
- WHEN OpenSpec validation checks are selected
- THEN the policy MUST include `di-effect repo openspec check live-spec-diff`
- AND the guard MUST share the same implementation used by archive closeout and promotion readiness

#### Scenario: live spec topology diagnostics reject ambiguous headings

- GIVEN live capability specs contain duplicate or blank `### Requirement:` or `#### Scenario:`
  headings
- WHEN `di-effect repo openspec check spec-topology` evaluates the live spec graph
- THEN the check MUST fail with the affected paths and heading titles
- AND the diagnostics MUST remain read-only rather than mutating live specs

#### Scenario: scenario heading renames are explicit live-spec diff deltas

- GIVEN a changed live spec renames one or more `#### Scenario:` headings without removing the
  underlying scenario behavior
- WHEN `di-effect repo openspec check live-spec-diff` evaluates changed delta specs
- THEN the guard MUST accept matching `- FROM Scenario:` and `- TO Scenario:` markers under a
  changed delta spec
- AND it MUST continue to reject scenario heading removals that lack explicit removal, requirement
  rename, or scenario rename evidence

#### Scenario: normalized heading anchor collisions are reported

- GIVEN live capability specs contain `### Requirement:` or `#### Scenario:` headings that normalize
  to the same anchor key after lowercasing and punctuation collapse
- WHEN `di-effect repo openspec check spec-topology` evaluates the live spec graph
- THEN the check MUST fail with the affected path, normalized anchor key, and heading titles
- AND the diagnostics MUST remain read-only rather than mutating live specs

### Requirement: Proposal Dynamic Facet Metadata Is Validated

Repository OpenSpec validation MUST treat proposal dynamic facet metadata as repo-local routing
context, validating declared facets against the tracked facet registry and enforcing active proposal
coverage policy without changing direct capability ownership semantics.

#### Scenario: Valid facet metadata passes

- GIVEN an active change proposal includes one or more `facet:<axis>=<value>` metadata entries on a
  capability bullet
- WHEN repository OpenSpec validation evaluates the proposal
- THEN every declared axis and value MUST resolve through the tracked dynamic facet registry
- AND the proposal remains valid when the facet metadata is consistent with the registry

#### Scenario: Unknown facet axis or value fails validation

- GIVEN an active change proposal includes a facet axis or value that is not present in the tracked
  registry
- WHEN repository OpenSpec validation evaluates the proposal
- THEN the change MUST fail validation
- AND the failure output MUST identify the unknown facet axis or value

#### Scenario: authoring guidance presents active facet coverage as mandatory

- GIVEN repository authoring guidance, proposal templates, or the capability taxonomy routing README
  describe active proposal capability bullets
- WHEN the guidance names dynamic facet metadata
- THEN it MUST describe active facet coverage as mandatory
- AND it MUST point contributors to the tracked dynamic facet coverage policy instead of defining a
  proposal-specific policy
- AND regression coverage MUST derive required axis tokens and accepted authority coverage tokens
  from that tracked policy rather than duplicating them as test-local constants
- AND regression coverage MUST derive the canonical policy path from the dynamic facet policy loader
  rather than matching only the policy filename

#### Scenario: schema and project config instructions present active facet coverage

- GIVEN the project OpenSpec configuration, custom schema instructions, or capability taxonomy
  routing guidance describe proposal capability metadata
- WHEN those instructions mention dynamic facets
- THEN they MUST describe active facet coverage as mandatory proposal metadata
- AND they MUST reference the tracked dynamic facet coverage policy
- AND they MUST list each required coverage axis and each accepted authority coverage axis from that
  policy so contributors see the full set of valid coverage choices
- AND they MUST describe authority coverage as an at-least-one axis group rather than as an
  exact-one axis requirement

### Requirement: Capability Registry And Taxonomy Projection Stay Consistent

Repository OpenSpec validation MUST fail when capability-local profiles, live capability specs, and
generated taxonomy projections drift from one another.

#### Scenario: Live specs and capability profiles diverge

- GIVEN a live capability spec is added, removed, or renamed
- WHEN the sibling `capability.toml` file is missing, duplicated, or stale
- THEN repository validation MUST fail
- AND the failure MUST identify the missing or stale capability profile

#### Scenario: Capability owner tuples remain unique

- GIVEN capability-local profiles declare family and owner tuple metadata
- WHEN repository validation checks the live topology
- THEN each live capability MUST resolve to a unique `family + owner_object + primary_invariant`
  tuple
- AND duplicated tuples MUST fail validation

#### Scenario: Capability profile facet hints resolve through the tracked facet registry

- GIVEN a capability-local profile declares decision axes or recommended facet values
- WHEN repository validation checks that profile
- THEN each declared axis and value MUST resolve through the tracked dynamic facet registry
- AND unknown axes or values MUST fail validation

#### Scenario: decision axes require profile-local recommendations

- GIVEN a capability-local profile declares an axis in `decision_axes`
- WHEN repository validation checks that profile
- THEN the same axis MUST be present under `recommended_facets`
- AND missing profile-local recommendations MUST fail validation with the capability and axis

#### Scenario: Generated taxonomy projection matches capability-local profiles

- GIVEN the repository publishes a generated taxonomy overview block in
  [`openspec/specs/README.md`](../README.md)
- WHEN repo-local OpenSpec validation runs
- THEN the rendered block MUST match the aggregated live capability specs and capability profiles
  exactly
- AND stale projection content MUST fail validation with a synchronization hint

### Requirement: Capability Routing Uses Canonical Names Only

Routing and reporting helpers MUST resolve proposal capability entries only by exact live capability
name. They MUST NOT rewrite archived history through aliases, `via=` metadata, or historical
normalization rules.

#### Scenario: exact live capability resolves directly

- GIVEN a proposal capability entry uses the canonical live capability name
- WHEN routing signals inspect that entry
- THEN the entry MUST resolve directly to that live capability
- AND the report MUST preserve the canonical capability name without rewrite metadata

#### Scenario: noncanonical capability remains unresolved

- GIVEN a proposal capability entry uses a capability label that is not a live capability name
- WHEN routing signals inspect that entry
- THEN the entry MUST remain unresolved
- AND the report MUST surface the unresolved label instead of silently guessing

### Requirement: Derived Taxonomy Overview Stays Synchronized

The published OpenSpec taxonomy overview MUST be derived from the live capability specs rather than
from a second hand-maintained routing registry.

#### Scenario: Generated capability overview matches live specs

- GIVEN [`openspec/specs/README.md`](../README.md) publishes a generated taxonomy overview block
- WHEN repo-local OpenSpec validation runs
- THEN the rendered block MUST match the live capability specs exactly
- AND missing generation markers or stale rendered content MUST fail validation with a sync hint

### Requirement: Repo OpenSpec Delta Parsing Supports Rename Semantics

Repository OpenSpec delta validation MUST accept `## RENAMED Requirements` sections for name-only
requirement changes.

#### Scenario: Renamed requirement delta is validated

- GIVEN a delta spec contains `## RENAMED Requirements`
- WHEN the validator reads the rename block
- THEN it MUST accept the delta layout
- AND the rename block MUST identify both the old and new requirement names

### Requirement: OpenSpec Routing Signal Evidence

Repository OpenSpec evidence surfaces MUST derive routing-signal snapshots from live capability
specs and tracked change metadata so maintainers can inspect route coverage, hotspots, metadata
gaps, unresolved routes, and facet drift without redefining taxonomy truth.

#### Scenario: Routing signal report derives live and historical inputs

- GIVEN the repository generates OpenSpec routing-signal evidence
- WHEN the generator evaluates live capability coverage
- THEN it MUST resolve live capabilities from `openspec/specs/<capability>/spec.md`
- AND it MUST project active or archived route usage from tracked `proposal.md` capability metadata
- AND missing historical usage MUST be represented as signal absence rather than fabricated
  ownership

#### Scenario: Archived noncanonical route history stays unresolved

- GIVEN an archived proposal uses a capability label that is not a live capability name
- WHEN routing-signal generation evaluates proposal history
- THEN the entry MUST remain unresolved
- AND the report MUST preserve the authored label instead of rewriting it into live ownership

#### Scenario: Routing signal evidence distinguishes metadata gaps

- GIVEN archived or active proposal history is incomplete
- WHEN routing-signal evidence is generated
- THEN entries with no `change=` metadata MUST be reported separately from unresolved route entries
- AND maintainers MUST be able to distinguish metadata gaps from truly unused live capabilities

### Requirement: Historical Facet Drift Stays Visible

Repository OpenSpec routing evidence MUST exclude invalid archived facet metadata from valid facet
coverage.

#### Scenario: Untranslatable archived facet metadata stays visible

- GIVEN archived facet metadata cannot be translated into the current tracked facet registry
- WHEN routing-signal evidence evaluates that entry
- THEN the invalid facet metadata MUST be reported separately
- AND the invalid values MUST NOT be counted as valid live facet coverage

### Requirement: Proposal Capability Contract Diagnostics Stay Consistent

Repo-local OpenSpec validation and routing consumers MUST interpret active proposal capability
sections through the same contract rules so direct-capability diagnostics stay consistent without
changing live capability ownership semantics.

#### Scenario: Missing section or malformed capability bullet is reported consistently

- GIVEN an active `proposal.md` omits a required capability section or contains a malformed
  capability bullet
- WHEN repo-local OpenSpec validation reads the proposal contract
- THEN the proposal MUST fail validation
- AND the failure output MUST identify the missing section or malformed bullet using the shared
  proposal contract rules

#### Scenario: Metadata and facet diagnostics survive shared proposal parsing

- GIVEN an active proposal bullet is parsed successfully but lacks required metadata or uses invalid
  dynamic facet values
- WHEN repo-local OpenSpec validation evaluates the parsed contract
- THEN the change MUST fail validation
- AND the failure output MUST preserve both metadata and dynamic-facet diagnostics for that
  capability

#### Scenario: Dynamic facet policy load failure does not erase parsed capability coverage

- GIVEN repo-local OpenSpec validation can parse proposal capability bullets but the tracked dynamic
  facet policy is invalid
- WHEN the shared proposal contract is read
- THEN the parsed capability entries MUST remain available to downstream validation consumers
- AND the contract MUST surface the facet-policy failure explicitly instead of silently dropping
  proposal coverage

### Requirement: Workspace Consistency Diagnostics Distinguish Invalid And Transitional States

Repo-local OpenSpec completeness reporting MUST fail impossible active/archive steady states while
explaining valid post-archive workspace transitions without redefining official CLI lifecycle
semantics. Pending lifecycle diagnostics MUST use the real repository worktree/index/untracked
state, not CI or command-plane bound changed-scope manifests that describe already committed diffs.

#### Scenario: Duplicate active and archived change slugs fail validation

- GIVEN one change slug resolves under both `openspec/changes/<slug>/` and
  `openspec/changes/archive/<date-slug>/`
- WHEN `check_openspec_change_completeness` runs
- THEN the check MUST fail
- AND the failure MUST identify the duplicate slug and both lifecycle locations

#### Scenario: Post-archive empty workspaces explain pending lifecycle mutations

- GIVEN no active change directories remain under [`openspec/changes/`](../../../README.md)
- AND the current worktree, index, or untracked files still have pending lifecycle mutations under
  [`openspec/changes/`](../../../README.md)
- WHEN `check_openspec_change_completeness` runs
- THEN the check MUST explain that official `openspec list` reflects post-archive state before
  commit
- AND it MUST NOT fail solely because those lifecycle mutations are still pending in the workspace

#### Scenario: Bound changed-scope archives do not imply a pending workspace

- GIVEN no active change directories remain under [`openspec/changes/`](../../../README.md)
- AND a CI or command-plane bound changed-scope manifest includes archived lifecycle paths from an
  already committed diff
- AND the real worktree, index, and untracked files are clean for those lifecycle paths
- WHEN `check_openspec_change_completeness` runs
- THEN the check MUST NOT report the post-archive pending-workspace advisory solely from the bound
  changed-scope paths

### Requirement: Live Spec Diff Guards Scenario Retention

Repo-local OpenSpec validation MUST detect accidental live-spec scenario deletion after archive or
manual spec edits.

#### Scenario: removed scenarios require explicit removal or rename deltas

- GIVEN a changed live spec under `openspec/specs/<capability>/spec.md`
- WHEN the changed diff removes one or more `#### Scenario:` headings
- AND the changed OpenSpec delta surface does not declare `## REMOVED Requirements` or
  `## RENAMED Requirements`
- THEN the repo-local OpenSpec guard MUST fail with the removed scenario headings and remediation
  guidance

#### Scenario: explicit removal or rename delta satisfies the guard

- GIVEN a changed live spec removes scenario headings
- WHEN the changed OpenSpec delta surface declares removed or renamed requirements
- THEN the live-spec diff guard MAY pass
- AND official OpenSpec validation and repo-local archive layout checks MUST still run separately

#### Scenario: removal authorization must be a delta spec heading

- GIVEN a changed live spec removes one or more scenario headings
- AND changed proposal, design, or task text merely mentions `## REMOVED Requirements` or
  `## RENAMED Requirements`
- WHEN the live-spec diff guard evaluates the changed OpenSpec delta surface
- THEN it MUST ignore non-delta-spec mentions of those marker strings
- AND it MUST only treat exact second-level headings in changed OpenSpec delta spec files as removal
  or rename authorization

#### Scenario: changed archived deltas match live requirement headings

- GIVEN an archived delta spec is part of the current changed path set
- WHEN `di-effect repo openspec check live-spec-diff` evaluates the checkout
- THEN archived `ADDED Requirements` and `MODIFIED Requirements` entries MUST name requirements
  present in the matching live capability spec
- AND archived `REMOVED Requirements` entries MUST name requirements absent from the matching live
  capability spec
- AND archived `RENAMED Requirements` `- TO:` targets MUST name requirements present in the matching
  live capability spec
- AND the guard MUST NOT scan all historical archives outside the current changed path set

#### Scenario: archive delta semantic consistency is task-scoped

- GIVEN `di-effect repo openspec check live-spec-diff` evaluates changed archived delta specs
- WHEN the command runs from a linked `task/*` worktree
- THEN it MUST check archived delta requirement semantics against matching live requirement headings
- AND when the command runs from a non-task branch such as primary `dev`
- THEN it MUST continue using archived delta specs as scope evidence without scanning their
  requirement semantics as the current task surface

#### Scenario: primary dev live-spec-diff excludes upstream history

- GIVEN `di-effect repo openspec check live-spec-diff` runs from the primary `dev` checkout
- WHEN `dev` is ahead of its upstream
- THEN the guard MUST NOT use the upstream range as its live spec diff base
- AND it MUST still inspect staged, unstaged, and untracked OpenSpec files

#### Scenario: task branches retain dev base range

- GIVEN `di-effect repo openspec check live-spec-diff` runs from a `task/*` branch without an
  upstream
- WHEN the guard resolves its live spec diff base
- THEN it MUST use `dev` as the comparison base

### Requirement: Routing Signals Report Facet Pressure

Repository OpenSpec routing-signal evidence MUST publish profile-aware facet pressure diagnostics
from valid proposal facet metadata without changing direct capability ownership semantics.

#### Scenario: valid facet outside decision axes is reported

- GIVEN a proposal route resolves to one live capability
- AND the proposal uses a valid dynamic facet axis
- AND the capability profile does not declare that axis in `decision_axes`
- WHEN `di-effect repo openspec routing-signals` builds its evidence payload
- THEN the payload MUST report the capability, axis, proposal path, and entry count as facet
  pressure
- AND the route MUST remain resolved to the original live capability

#### Scenario: valid facet value outside recommendations is reported

- GIVEN a proposal route resolves to one live capability
- AND the proposal uses a valid dynamic facet axis and value
- AND the capability profile does not list that value under `recommended_facets`
- WHEN `di-effect repo openspec routing-signals` builds its evidence payload
- THEN the payload MUST report the capability, axis, value, proposal path, and entry count as facet
  pressure
- AND the diagnostic MUST remain advisory rather than a validation failure

#### Scenario: unused declared facet axes stay visible

- GIVEN the tracked facet registry declares one or more dynamic facet axes
- WHEN routing-signal evidence is generated
- THEN the payload MUST identify declared axes that have no usage in scanned proposal history
- AND those unused axes MUST remain review signals rather than automatic registry deletions

### Requirement: Routing Signals Publish Profile Repair Candidates

Repository OpenSpec routing-signal evidence MUST publish advisory profile-repair candidates derived
from facet pressure while preserving full raw pressure evidence.

#### Scenario: facet pressure creates review candidates

- GIVEN routing-signal evidence contains decision-axis pressure or recommendation pressure
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN the payload MUST include profile repair candidates with action, target surface, priority,
  capability, axis, entry counts, active counts, and proposal paths
- AND the original facet-pressure rows MUST remain available as raw evidence

#### Scenario: unused declared axes create registry review candidates

- GIVEN the tracked facet registry declares a dynamic facet axis
- AND scanned proposal history contains no usage for that axis
- WHEN routing-signal evidence is generated
- THEN the payload MUST include an advisory registry-retention review candidate for that axis
- AND the candidate MUST NOT remove or rewrite the registry entry automatically

#### Scenario: Markdown stays bounded while JSON stays complete

- GIVEN profile repair candidate evidence contains more rows or proposal paths than are useful for
  routine review
- WHEN routing-signal Markdown is rendered
- THEN the Markdown output MAY limit displayed candidates and proposal paths
- AND the JSON payload MUST retain the complete candidate evidence

### Requirement: Profile Repair Plan Command Is Read Only

Repository OpenSpec validation tooling MUST expose a read-only profile repair plan command that
materializes profile repair candidates into review artifacts without mutating OpenSpec owner
surfaces.

#### Scenario: command emits complete JSON and bounded Markdown

- GIVEN routing-signal evidence contains profile repair candidates
- WHEN an operator runs `di-effect repo openspec profile-repair plan`
- THEN the command MUST write a JSON plan containing the full candidate queue
- AND the command MUST write a bounded Markdown review summary
- AND each candidate MUST identify the SSOT path and next review step

#### Scenario: warning-only gates do not fail historical pressure

- GIVEN profile repair candidates include high-history pressure or unused declared facet axes
- WHEN the profile repair plan command evaluates warning gates
- THEN the command MUST report warning entries in the plan payload
- AND it MUST NOT fail solely because historical pressure or unused-axis warnings exist

#### Scenario: active pressure stays visible

- GIVEN active OpenSpec proposal history introduces profile pressure
- WHEN the profile repair plan command evaluates warning gates
- THEN the command MUST report an active-pressure warning
- AND the warning MUST preserve the related candidate evidence for review

### Requirement: Unused-Axis Repair Candidates Respect Live Profile Usage

Repository OpenSpec routing evidence MUST distinguish dynamic facet axes that lack proposal usage
from axes that are retained by live capability profiles.

#### Scenario: profile-used axes are not unused registry candidates

- GIVEN the tracked facet registry declares one dynamic facet axis
- AND no scanned proposal history uses that axis
- AND at least one live capability profile declares that axis in `decision_axes` or
  `recommended_facets`
- WHEN routing-signal evidence derives profile repair candidates
- THEN it MUST NOT emit an unused-axis registry-retention candidate for that axis
- AND it MUST preserve that profile usage as retained topology evidence

#### Scenario: truly unused registry axes remain review candidates

- GIVEN the tracked facet registry declares one dynamic facet axis
- AND no scanned proposal history uses that axis
- AND no live capability profile declares that axis in `decision_axes` or `recommended_facets`
- WHEN routing-signal evidence derives profile repair candidates
- THEN it MUST emit an advisory registry-retention review candidate for that axis
- AND the candidate MUST remain non-mutating evidence

### Requirement: Routing Signals Publish Residual Governance

Repository OpenSpec routing-signal artifacts MUST publish residual governance metadata that
distinguishes archived facet diagnostics, live capability adoption signals, and profile repair state
without changing route resolution behavior.

#### Scenario: routing JSON separates archived invalid facets

- GIVEN routing-signal evidence records invalid facet metadata from archived proposal history
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN the payload MUST include `residual_governance.archive_facet_metadata`
- AND that object MUST identify archived invalid facet count, active invalid facet count, handling,
  and the dynamic facet registry SSOT

#### Scenario: routing JSON separates no-history capabilities

- GIVEN live capability specs exist without scanned proposal history
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN the payload MUST include `residual_governance.live_capability_adoption`
- AND that object MUST list the no-history capability ids and classify them as adoption signals

#### Scenario: Markdown renders residual governance

- GIVEN routing-signal JSON contains residual governance metadata
- WHEN routing-signal Markdown is rendered
- THEN the Markdown MUST include a `Residual Governance` section
- AND the section MUST preserve routing, profile-repair, and unresolved-route counts as separate
  concepts

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit evidence enumerates boundary coverage

- GIVEN maintainers audit OpenSpec SDD control-plane coverage
- WHEN validation evidence is gathered
- THEN the evidence MUST identify the relevant SSOT surfaces, derived projections, validation gates,
  and residual review signals
- AND each item MUST retain enough path or command identity for maintainers to trace it back to the
  owning surface

#### Scenario: audit evidence does not mutate control-plane surfaces

- GIVEN validation evidence reports missing coverage, stale projections, archived diagnostics, or
  workspace residue
- WHEN the audit completes
- THEN the evidence MUST remain read-only
- AND any mutation to live specs, capability profiles, dynamic facet policy, active changes, archive
  history, or generated projections MUST occur through a separate explicit OpenSpec change

#### Scenario: audit evidence distinguishes gaps from owner decisions

- GIVEN an audit identifies an uncovered facet, duplicated subject, missing gate, stale projection,
  or residual archive diagnostic
- WHEN maintainers review the finding
- THEN the finding MUST be classified as a gap or residual signal
- AND it MUST NOT imply a capability split, owner merge, facet registry mutation, or archive rewrite
  until maintainers accept that remediation through the normal change lifecycle

#### Scenario: audit command emits traceable read-only artifacts

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command completes
- THEN it MUST write JSON and Markdown artifacts under the canonical OpenSpec artifact root
- AND the JSON payload MUST group rows by boundary class
- AND each row MUST include either a repo-relative path or a public command identity
- AND every row MUST mark direct mutation as disallowed from the audit surface

#### Scenario: audit row inventory has a canonical owner

- GIVEN the control-plane audit builds read-only OpenSpec SDD evidence rows
- WHEN report assembly consumes those rows
- THEN the row inventory MUST be owned by a canonical inventory module
- AND report rendering MUST NOT be the source of truth for row definitions
- AND extracting the inventory MUST preserve the emitted row evidence

#### Scenario: audit row construction uses a canonical contract

- GIVEN the control-plane audit inventory builds read-only evidence rows
- WHEN a row is emitted
- THEN required row fields MUST be populated through canonical row contract builders
- AND the inventory module MUST NOT duplicate the row shape contract
- AND using the row contract builders MUST preserve emitted row evidence

#### Scenario: audit rows publish boundary rationale

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN each audit row MUST publish a boundary rationale
- AND the rationale MUST explain the row boundary classification without granting mutation authority

#### Scenario: audit rows publish lifecycle facet bridge metadata

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN each audit row MUST publish lifecycle-stage and facet-dimension bridge metadata
- AND bridge metadata MUST remain read-only evidence rather than facet vocabulary authority

#### Scenario: audit payload summarizes trace evidence kinds

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN the payload MUST include a trace summary object
- AND the trace summary MUST count rows by trace kind

#### Scenario: audit payload summarizes owner capabilities and artifacts

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN the payload MUST include owner-capability and artifact-path summaries
- AND those summaries MUST be derived from row-level audit evidence

#### Scenario: audit payload summarizes lifecycle facet bridge coverage

- GIVEN audit rows publish lifecycle/facet bridge metadata
- WHEN the command builds its JSON payload and Markdown report
- THEN the payload MUST include a bridge summary derived from rows
- AND Markdown MUST render lifecycle-stage and facet-dimension counts

#### Scenario: audit command stays in help and type proof surfaces

- GIVEN `di-effect repo openspec control-plane-audit` is published as a repository CLI command
- WHEN maintainers run the CLI help contract and tooling type proof
- THEN the tracked help contract lock MUST include the audit command
- AND the audit payload summary MUST expose boundary-class counts without untyped nested indexing
- AND `di-effect repo check quality ty packages/di-effect-tooling` MUST pass for the audit report
  builder

#### Scenario: audit command remains a projection rather than a gate

- GIVEN audit rows include missing coverage classes, stale projection classes, archived diagnostics,
  or workspace residue classes
- WHEN the command renders its report
- THEN it MUST classify those rows as review evidence
- AND it MUST NOT fail solely because review evidence exists
- AND existing validation commands MUST remain the enforcement surfaces for their own checks

#### Scenario: audit payload classifies row coverage status

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN each row MUST include a coverage status that distinguishes covered rows, gap rows, and review
  evidence rows
- AND each boundary-class summary MUST count its rows by coverage status
- AND the top-level summary MUST count covered, gap, and review rows across the whole payload

#### Scenario: audit status does not create a blocking gate

- GIVEN the audit payload contains one or more gap or review rows
- WHEN the control-plane audit command completes
- THEN the command MUST still complete as a read-only report
- AND mutation or enforcement MUST remain owned by explicit OpenSpec changes and existing validation
  gates rather than by the audit status projection

#### Scenario: audit payload publishes integrity checks

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN the payload MUST include an integrity object
- AND the integrity object MUST check row id uniqueness, known boundary classes, trace identity,
  known coverage status, and explicit audit mutation policy
- AND the top-level summary MUST publish integrity status and integrity issue count

#### Scenario: audit integrity remains read-only review evidence

- GIVEN the audit integrity object reports duplicate row ids, unknown boundary classes, missing
  trace identity, missing coverage status, or missing mutation policy
- WHEN the command completes
- THEN it MUST report those integrity issues as review evidence
- AND it MUST NOT mutate the audit inventory, OpenSpec truth surfaces, generated projections, or
  validation gate definitions directly

#### Scenario: audit residual rows publish bounded disposition

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds residual review rows
- THEN each residual row MUST publish a residual disposition token
- AND each residual row MUST publish a resolution channel and closure action
- AND those fields MUST remain read-only evidence rather than direct mutation authority

#### Scenario: audit integrity checks residual disposition metadata

- GIVEN an audit row is classified as a residual signal
- WHEN the audit integrity object is built
- THEN the integrity object MUST check that the residual row publishes a known residual disposition
- AND it MUST check that the residual row publishes a known resolution channel
- AND missing residual disposition metadata MUST be reported as review evidence without making the
  audit command a blocking gate

#### Scenario: audit payload summarizes residual dispositions

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN the payload MUST include a residual summary object
- AND the residual summary MUST count residual rows by disposition token and resolution channel
- AND the top-level summary MUST expose residual disposition and resolution-channel cardinality as
  scalar counts

#### Scenario: audit residual summary remains row-derived

- GIVEN residual rows publish disposition and resolution-channel metadata
- WHEN residual summary counts are rendered
- THEN the summary MUST be derived from those rows
- AND it MUST NOT mutate residual rows, OpenSpec truth surfaces, generated projections, or
  validation gate definitions

#### Scenario: audit integrity verifies residual summary consistency

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify that the residual summary matches row-level residual disposition data
- AND mismatched residual summary fields MUST be reported as review evidence
- AND the audit command MUST remain read-only and non-blocking

#### Scenario: audit integrity verifies boundary rationale and residual combinations

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify that rows publish boundary rationale
- AND integrity MUST verify that residual disposition and resolution-channel combinations are known
- AND missing rationale or incompatible residual combinations MUST be reported as review evidence

#### Scenario: audit integrity verifies lifecycle facet bridge evidence

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify bridge metadata presence and known lifecycle/facet tokens
- AND integrity MUST verify that the bridge summary matches row-level bridge evidence
- AND bridge issues MUST be reported as review evidence without making the audit command blocking

#### Scenario: agent closeout guidance preserves local OpenSpec lifecycle order

- GIVEN an agent performs a tracked SDD/OpenSpec change
- WHEN the agent follows repository OpenSpec change workflow guidance
- THEN the workflow MUST require a linked task worktree before tracked edits
- AND it MUST require OpenSpec validation, control-plane audit evidence, official archive, commit,
  and primary-checkout task closeout in that order
- AND unrelated dirty or retained worktrees MUST remain outside cleanup scope

#### Scenario: batch closeout verifies completed OpenSpec task residue

- GIVEN an agent executes multiple SDD/OpenSpec phases as separate linked task worktrees
- WHEN the final phase has completed archive, commit, and task-branch closeout
- THEN the workflow MUST require batch-local verification that completed `task/openspec-*` branches
  and worktrees no longer appear
- AND it MUST require read-only task-closeout audit, worktree residue inspection, and
  `git worktree prune --dry-run` evidence
- AND unrelated dirty, retained, handoff, or experiment worktrees MUST remain outside cleanup scope

#### Scenario: audit integrity verifies summary count surfaces

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify that top-level and boundary-class summary counts match row-level audit
  evidence
- AND mismatched summary fields MUST be reported as review evidence
- AND the audit command MUST remain read-only and non-blocking

#### Scenario: audit integrity verifies trace summary consistency

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify that row trace kinds match row trace fields
- AND integrity MUST verify that the trace summary matches row-level trace evidence
- AND mismatched trace fields MUST be reported as review evidence

#### Scenario: audit integrity verifies owner and artifact summaries

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify that owner and artifact summaries match row-level audit evidence
- AND mismatched owner or artifact summary fields MUST be reported as review evidence

### Requirement: Routing Summary Separates Invalid Facet Lifecycle Counts

Repository OpenSpec routing-signal summary JSON MUST distinguish active invalid facet metadata from
archived invalid facet diagnostics while preserving total inventory compatibility.

#### Scenario: routing summary publishes lifecycle split counts

- GIVEN routing-signal evidence records invalid facet metadata from active and archived proposals
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN `summary.active_invalid_facet_entries` MUST count active invalid facet entries
- AND `summary.archived_invalid_facet_entries` MUST count archived invalid facet entries
- AND `summary.invalid_facet_entries` MUST remain the total invalid facet entry count

#### Scenario: routing summary Markdown labels active repair pressure

- GIVEN routing-signal JSON contains active, archived, and total invalid facet summary counts
- WHEN routing-signal Markdown is rendered
- THEN the header summary MUST label active invalid facet entries separately from archived invalid
  facet entries
- AND the total invalid facet entry count MUST remain visible as inventory rather than active-only
  repair pressure

### Requirement: Topology Health Separates Invalid Facet Lifecycle Counts

Repository OpenSpec routing-signal topology health MUST distinguish active invalid facet repair
pressure from archived invalid facet diagnostics while preserving total inventory compatibility.

#### Scenario: topology health publishes lifecycle split counts

- GIVEN routing-signal evidence records invalid facet metadata from active and archived proposals
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN `topology_health.resolution_issue_counts.active_invalid_facet_entries` MUST count active
  invalid facet entries
- AND `topology_health.resolution_issue_counts.archived_invalid_facet_entries` MUST count archived
  invalid facet entries
- AND `topology_health.resolution_issue_counts.invalid_facet_entries` MUST remain the total invalid
  facet entry count

#### Scenario: topology health Markdown labels active invalid facet pressure

- GIVEN routing-signal JSON contains active, archived, and total topology health invalid facet
  counts
- WHEN routing-signal Markdown is rendered
- THEN the topology health section MUST label active invalid facet entries as repair pressure
- AND archived invalid facet entries MUST remain visible as diagnostic inventory

### Requirement: Facet Issue Inventory Classifies Lifecycle State

Repository OpenSpec routing-signal artifacts MUST classify detailed invalid facet metadata as active
repair pressure or archived diagnostic inventory while preserving the compatibility detail list.

#### Scenario: routing JSON publishes facet issue inventory metadata

- GIVEN routing-signal evidence records invalid facet metadata from active and archived proposals
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN the payload MUST include `facet_issue_inventory`
- AND `facet_issue_inventory.active_invalid_facet_entries` MUST count active invalid facet entries
- AND `facet_issue_inventory.archived_invalid_facet_entries` MUST count archived invalid facet
  entries
- AND `facet_issue_inventory.invalid_facet_entries` MUST remain the total invalid facet entry count
- AND `facet_issues` MUST remain the detailed compatibility list

#### Scenario: routing Markdown renders invalid facet metadata inventory

- GIVEN routing-signal JSON contains invalid facet metadata details
- WHEN routing-signal Markdown is rendered
- THEN the detailed invalid facet section MUST identify itself as inventory
- AND each rendered row MUST identify active invalid facet entries as repair pressure or archived
  invalid facet entries as diagnostic inventory

### Requirement: Capability Profile Validation Enforces Facet Coverage Policy

Repository OpenSpec validation MUST fail capability-local profiles that do not satisfy the tracked
dynamic facet coverage policy.

#### Scenario: missing required profile coverage axis fails validation

- GIVEN the dynamic facet registry marks `lifecycle` and `surface` as mandatory profile coverage
  axes
- AND a capability-local profile omits one of those axes from both `decision_axes` and
  `recommended_facets`
- WHEN `di-effect repo openspec check capability-profiles` runs
- THEN validation MUST fail
- AND the failure MUST identify the capability and missing required coverage axis

#### Scenario: missing authority coverage group fails validation

- GIVEN the dynamic facet registry declares an authority coverage group containing `authority`,
  `support_status`, and `backend_boundary`
- AND a capability-local profile declares none of those axes in `decision_axes` or
  `recommended_facets`
- WHEN `di-effect repo openspec check capability-profiles` runs
- THEN validation MUST fail
- AND the failure MUST identify the capability and accepted authority coverage axes

#### Scenario: invalid coverage policy fails before profile enforcement

- GIVEN the dynamic facet registry coverage policy references an axis not declared in the registry
- WHEN dynamic facet policy validation runs
- THEN validation MUST fail
- AND capability-profile checks MUST NOT treat the unknown coverage axis as satisfied

#### Scenario: invalid policy metadata fails before coverage consumers

- GIVEN the dynamic facet registry omits `[meta]` or declares invalid identity metadata
- WHEN dynamic facet policy validation runs
- THEN validation MUST fail before capability profile or active proposal coverage consumers treat
  the registry as valid
- AND accepted metadata MUST require positive integer `version`, `active` `status`, and `updated` in
  `YYYY-MM-DD` format

#### Scenario: shared coverage policy loader remains surface-neutral

- GIVEN capability profile validation and active proposal validation both load the dynamic facet
  coverage policy
- WHEN maintainers inspect the shared loader contract
- THEN the loader MUST describe the policy as dynamic facet coverage policy
- AND it MUST NOT describe the policy as capability-profile-only coverage

### Requirement: Active Proposal Validation Enforces Facet Coverage Policy

Repository OpenSpec validation MUST require active proposal capability bullets to declare dynamic
facet metadata that satisfies the tracked facet coverage policy.

#### Scenario: missing active proposal coverage facet fails validation

- GIVEN the dynamic facet coverage policy marks `lifecycle` and `surface` as mandatory axes
- AND an active proposal capability bullet omits one of those facet axes
- WHEN `di-effect repo openspec check change-completeness` runs
- THEN validation MUST fail
- AND the failure MUST identify the capability and missing coverage axis

#### Scenario: missing active proposal authority facet fails validation

- GIVEN the dynamic facet coverage policy declares an authority axis group
- AND an active proposal capability bullet declares none of the group axes
- WHEN `di-effect repo openspec check change-completeness` runs
- THEN validation MUST fail
- AND the failure MUST identify the capability and accepted authority coverage axes

#### Scenario: archived proposals are not retroactively failed

- GIVEN archived proposal history predates mandatory facet coverage
- WHEN routing evidence reads the archived proposal text
- THEN the parser MUST preserve the proposal entries without requiring new facet coverage
- AND active change completeness MUST remain the gate that enforces the stricter rule

#### Scenario: active proposal validation reuses the shared coverage policy loader

- GIVEN active proposal validation requires dynamic facet coverage
- WHEN it loads coverage policy
- THEN it MUST use the same tracked dynamic facet coverage policy loader as capability profile
  validation
- AND it MUST NOT define proposal-local coverage axes or authority axis groups
