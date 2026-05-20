# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, and second-order meta-skill signals while preserving
tracked skill activation contracts as the coverage authority.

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
