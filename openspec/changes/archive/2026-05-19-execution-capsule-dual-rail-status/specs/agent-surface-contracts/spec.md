# Delta for agent-surface-contracts

---

## MODIFIED Requirements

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

- GIVEN a follow-up agent resumes a long-running repository task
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
  readiness, and extraction queue refs
- AND coordination attention MUST block autocontinuation before any implementation slice is selected
- AND the payload MUST expose one selected next action authority
- AND deeper coordination, readiness, capability-readiness, and extraction corpus details MUST remain
  available through referenced commands instead of embedded full reports

#### Scenario: global execution capsule skips landed dual-rail slices

- GIVEN governance and capability readiness slices carry current-LTS landed status and evidence refs
- WHEN the global execution capsule selects the next action
- THEN it MUST skip those landed slices as implementation prompts
- AND it MUST expose remaining blocker refs for unsupported mutation, provider execution, rollback,
  and target topology
- AND it MUST select a bounded actionable extraction corpus slice when no unlanded current-LTS rail slice
  remains

#### Scenario: global execution capsule carries bounded coordination summary

- GIVEN coordination history contains stale, archived, or omitted peer information
- WHEN the global execution capsule is emitted
- THEN it MUST expose compact dirty/omitted worktree counts and storage/residue summary fields
- AND it MUST keep detailed coordination records behind deep context command refs
