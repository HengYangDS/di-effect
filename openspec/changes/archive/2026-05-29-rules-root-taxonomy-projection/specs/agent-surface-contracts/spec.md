# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth. Rules-root closed lookup
taxonomies MUST project from the guide contract owner when they encode authority order, rule kernel
fields, coverage axes, header grammar, placement taxonomy, or entrypoint rows.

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

#### Scenario: guideline indexes project from the taxonomy owner

- GIVEN the guideline taxonomy is declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN [rules/guidelines/README.md][guide-guidelines-index] or
  [rules/guidelines/appendices/README.md][guide-guidelines-appendices-index] lists guideline
  documents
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

[guide-guidelines-appendices-index]: ../../../../../../rules/guidelines/appendices/README.md
[guide-guidelines-entrypoint]: ../../../../../../rules/guidelines.md
[guide-guidelines-index]: ../../../../../../rules/guidelines/README.md
