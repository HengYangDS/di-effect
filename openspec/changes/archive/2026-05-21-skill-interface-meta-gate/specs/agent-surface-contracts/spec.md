# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill evaluation contract drift and lifecycle coverage, external
skill provenance gaps, deterministic skill-evaluation report status, portfolio eval coverage
posture, and eval coverage task projection while preserving tracked skill activation contracts as
the coverage authority and excluding runtime artifact paths from coverage-gap candidates.

#### Scenario: unknown skill invocation becomes a candidate row

- GIVEN retained evidence mentions an unknown `$skill` token or an explicit `missing skill: <name>`
  marker
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include an `unmapped_skill_invocation` row with category `evidence_new_skill`
- AND the row MUST preserve evidence source paths and source count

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
- WHEN an evidence scan mines inputs after those files are written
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

#### Scenario: present skill eval contracts are validated

- GIVEN a tracked skill publishes `skills/<skill>/eval.yaml`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST validate the eval root, version, declared skill identity, and cases
- AND invalid eval contracts MUST emit deterministic opportunity rows
- AND eval validation MUST NOT replace `skills/<skill>/agents/interface.yaml` or activation coverage
  contracts

#### Scenario: skill eval contracts require lifecycle case coverage

- GIVEN a tracked skill publishes `skills/<skill>/eval.yaml`
- WHEN `di-effect repo opportunity skill-scan` or `di-effect repo opportunity skill-eval` validates
  the contract
- THEN the contract MUST include `positive_activation`, `negative_activation`,
  `boundary_activation`, and `closure_validation` case kinds
- AND missing required case kinds MUST emit deterministic opportunity rows or failing eval findings
  that name the missing kinds
- AND the required case-kind list MUST be shared by the scanner and eval report builder

#### Scenario: meta-skill guidance requires behavior proof

- GIVEN active `SKILL.md` guidance discusses meta skills, skill evaluation, trigger accuracy,
  negative controls, or forward tests
- WHEN the skill does not publish `skills/<skill>/eval.yaml`
- THEN `di-effect repo opportunity skill-scan` MUST emit a `missing_eval_contract` row
- AND the row MUST stay in the structural skill portfolio category rather than evidence-backed
  new-skill or contract-gap categories

#### Scenario: skill eval runner emits deterministic artifacts

- GIVEN one or more tracked skills publish `skills/<skill>/eval.yaml`
- WHEN `di-effect repo opportunity skill-eval` builds its report
- THEN it MUST emit JSON and Markdown artifacts under the canonical skill artifact root
- AND the report MUST summarize contract count, case count, pass count, warning count, failure
  count, and findings
- AND closeout gate mode MUST exit non-zero when failing eval findings remain

#### Scenario: skill eval runner validates references without execution

- GIVEN an eval case declares expected skills, forbidden skills, expected pre-reads, or validation
  commands
- WHEN `di-effect repo opportunity skill-eval` evaluates the case
- THEN it MUST verify referenced skills and pre-read paths against tracked repository state
- AND it MUST resolve validation commands against the public command plane
- AND it MUST NOT execute prompt text or arbitrary validation commands

#### Scenario: skill eval runner classifies portfolio coverage

- GIVEN tracked skills exist with or without `skills/<skill>/eval.yaml`
- WHEN `di-effect repo opportunity skill-eval` builds its report
- THEN it MUST emit a coverage row for each tracked skill
- AND each row MUST classify the skill as covered, required, recommended, or optional
- AND coverage classification MUST derive high-impact recommendations from tracked activation
  contracts instead of a parallel routing registry

#### Scenario: recommended coverage stays warning-only

- GIVEN a skill lacks `eval.yaml`
- AND its activation contract shows high-impact governed scope
- WHEN `di-effect repo opportunity skill-eval --fail-on-findings` runs
- THEN the missing coverage SHOULD be reported as a warning finding
- AND the command MUST NOT exit non-zero unless failing findings remain

#### Scenario: eval coverage findings become local task rows

- GIVEN `di-effect repo opportunity skill-eval` has emitted coverage findings in
  `var/artifacts/skills/eval_report.json`
- WHEN `di-effect repo opportunity skill-eval-sync --apply` runs
- THEN it MUST write `var/artifacts/skills/eval_tasks.json`
- AND each task MUST preserve the source finding id, skill, coverage status, severity, evidence, and
  coverage reasons
- AND it MUST project only `eval_coverage_required` and `eval_coverage_recommended` findings

#### Scenario: eval coverage sync preserves source authority boundaries

- GIVEN structural skill opportunities are stored in `var/artifacts/skills/opportunities.json`
- AND eval coverage posture is stored in `var/artifacts/skills/eval_report.json`
- WHEN task projection commands run
- THEN `di-effect repo opportunity skill-sync` MUST continue to project structural opportunity rows
- AND `di-effect repo opportunity skill-eval-sync` MUST continue to project eval coverage backlog
  rows
- AND neither command MUST duplicate coverage classification rules from activation contracts

#### Scenario: runtime evidence paths do not become coverage gaps

- GIVEN retained evidence text mentions repeated `var/**` runtime artifact paths
- WHEN `di-effect repo opportunity skill-scan` builds uncovered path evidence rows
- THEN it MUST NOT emit `uncovered_path_evidence` rows for those runtime paths
- AND it MUST still read approved retained evidence files as evidence sources

#### Scenario: shared OpenSpec action skills prove lifecycle boundaries

- GIVEN the tracked shared `openspec-*` action skills define adjacent lifecycle actions
- WHEN they publish `skills/<skill>/eval.yaml`
- THEN `di-effect repo opportunity skill-eval` MUST validate their positive, negative, boundary, and
  closure cases
- AND the contracts MUST preserve the shared skill bodies as the agent-facing workflow source
