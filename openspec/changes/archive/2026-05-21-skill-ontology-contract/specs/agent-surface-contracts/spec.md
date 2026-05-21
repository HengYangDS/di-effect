# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Subject-Owned Skill Portfolio Contract

Tracked repository skills MUST be governed by one machine-readable subject-owned activation contract
that defines ownership, composition, lifecycle, and retired-name boundaries without introducing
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
- THEN the row MUST declare at least one `supports` target
- AND each `supports`, `may_coactivate`, or `excludes` target MUST reference a known skill row

#### Scenario: overlapping activation coverage is explicit

- GIVEN two skill rows match the same tracked repository path
- WHEN full skill activation closure is validated
- THEN the pair MUST be connected by `may_coactivate`, `supports`, or `excludes`
- AND an undeclared overlap MUST emit an `overlap_contract` issue naming the skill pair and path

#### Scenario: retired skill names are denied on active surfaces

- GIVEN version 2 contract metadata declares retired skill names
- WHEN active agent, docs, rules, or skill surfaces are scanned
- THEN retired names MUST NOT remain outside the retired-name denylist itself
- AND residue MUST emit a `retired_skill_name_residue` issue

### Requirement: Skill Evaluation Covers Composition And Conflict Cases

Tracked skill evaluation contracts MUST support explicit composition and conflict-resolution cases
so the portfolio can prove multi-skill routing behavior without replacing the required lifecycle
case kinds.

#### Scenario: composition cases name primary and supporting skills

- GIVEN `skills/<skill>/eval.yaml` includes a `composition_activation` case
- WHEN skill-scan or skill-eval validates the eval contract
- THEN the case MUST declare `expected_primary_skill`
- AND it MUST declare at least one `expected_supporting_skills` entry
- AND referenced skills MUST resolve to known tracked skills

#### Scenario: conflict cases name the selected primary skill

- GIVEN `skills/<skill>/eval.yaml` includes a `conflict_resolution` case
- WHEN skill-scan or skill-eval validates the eval contract
- THEN the case MUST declare `expected_primary_skill`
- AND referenced skills MUST resolve to known tracked skills

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill evaluation contract drift and lifecycle coverage, external
skill provenance gaps, deterministic skill-evaluation report status, portfolio eval coverage
posture, eval coverage task projection, and activation-contract health while preserving tracked
skill activation contracts as the coverage authority and excluding runtime artifact paths from
coverage-gap candidates.

#### Scenario: activation contract findings become portfolio opportunities

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` has validation issues
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN each skill activation contract issue MUST be projected as a `portfolio_contract` opportunity
- AND the projected row MUST preserve the validation issue key, evidence message, and policy path

#### Scenario: skill eval runner summarizes composition posture

- GIVEN one or more eval contracts include `composition_activation` or `conflict_resolution` cases
- WHEN `di-effect repo opportunity skill-eval` builds its report
- THEN the summary MUST include composition case count, passing composition case count, and
  conflict-resolution case count
- AND activation-contract primary-owner conflicts and retired-name residue counts MUST be visible in
  the summary when those findings exist
