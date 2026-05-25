# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Subject-Owned Skill Portfolio Contract

Tracked repository skills MUST be governed by one machine-readable subject-owned activation contract
that declares each active skill's subject, operation, authority, lifecycle, composition edges, and
compatibility aliases for retired skill names.

#### Scenario: version 2 contracts require subject ownership fields

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` uses contract version 2
- WHEN skill activation contracts are validated
- THEN each active skill row MUST declare `subject`, `operation`, `authority`, and `lifecycle`
- AND no active skill subject may have more than one primary owner

#### Scenario: action skills declare their parent owner

- GIVEN a skill row declares `authority = "action"`
- WHEN the activation contract is validated
- THEN it MUST declare `supports` for at least one primary skill
- AND each `supports`, `may_coactivate`, or `excludes` target MUST reference a known skill row

#### Scenario: overlapping path ownership is explicit

- GIVEN two skill rows match the same tracked repository path
- WHEN full skill activation closure is validated
- THEN the skill pair MUST be linked by `may_coactivate`, `supports`, or `excludes`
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
