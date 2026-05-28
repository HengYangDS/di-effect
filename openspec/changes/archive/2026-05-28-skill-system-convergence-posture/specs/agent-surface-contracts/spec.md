## MODIFIED Requirements

### Requirement: Skill Opportunity Evidence Mining Is Bounded And Taxonomic

Skill opportunity discovery MUST mine bounded runtime evidence into stable opportunity categories
without creating new skill subjects from generic discovery-loop prose.

#### Scenario: skill opportunity report exposes bounded skill-system convergence posture

- GIVEN `di-effect repo opportunity skill-scan` builds the skill opportunity report
- WHEN the report has current opportunity rows, evidence storage audit, coverage matrix, and
  skill-proof posture available
- THEN it MUST include one derived `skill_system_convergence` object
- AND that object MUST summarize Phase 0 through Phase 6 residual families for activation discovery,
  proof relations, evidence storage, gate layering, CI runtime evidence, repo governance surfaces,
  and GitLab project governance
- AND each family row MUST name `closed`, `known_residual`, or `deferred_owned` status plus an
  owning existing skill and next gate
- AND the Markdown report MUST render the same bounded convergence posture without creating a new
  skill, proof ledger, registry, or datastore authority
