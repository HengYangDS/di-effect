# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Evidence Mining Is Bounded And Taxonomic

Skill opportunity discovery MUST mine bounded runtime evidence into stable opportunity categories
without creating new skill subjects from generic discovery-loop prose.

#### Scenario: meta-skill evidence rows use the portfolio owner

- GIVEN retained evidence maps to a bounded meta-skill family such as `evaluate`, `compose`,
  `lifecycle`, `represent`, or `safety`
- WHEN `di-effect repo opportunity skill-scan` emits the opportunity row
- THEN the row MUST name `di-effect-skill-portfolio-governance` as `skill`
- AND the row MUST preserve the family name in `meta_skill_kind`
- AND the row id MUST remain unique per meta-skill kind
- AND the scanner MUST NOT present the meta family as an ordinary candidate skill name
