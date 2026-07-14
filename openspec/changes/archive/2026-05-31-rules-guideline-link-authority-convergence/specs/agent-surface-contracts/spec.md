# Delta for agent-surface-contracts

---

## MODIFIED Requirements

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
- THEN it MUST NOT state that `packages/removed wrapper package` or
  `.config/tooling/repo/runtime-floor-policy.toml` is the active repository-approved compatibility
  boundary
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
- AND pre-floor Python compatibility guidance MUST be rejected before merge

#### Scenario: AI Assistant rule taxonomy projects from the guide contract owner

- GIVEN the AI Assistant rule projection taxonomy is declared in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `.aiassistant/rules/README.md` renders host projection role content
- THEN that section MUST be a bounded docs auto-block projection
- AND the projection MUST derive from configured AI Assistant role rows rather than a
  hand-maintained Markdown list
- AND docs auto-block validation MUST report drift before merge when the rendered wrapper README no
  longer matches the guide contract owner

[guide-guidelines-entrypoint]: ../../../../../../rules/guidelines.md
[guide-guidelines-index]: ../../../../../../rules/guidelines/README.md
[guide-guidelines-reference-index]: ../../../../../../rules/guidelines/reference/README.md
