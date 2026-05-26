# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not as unbounded query documents.

#### Scenario: Chronicle skill evidence uses bounded row projection

- GIVEN the local Chronicle fact stream exists at `var/system/chronicle.jsonl`
- AND recent Chronicle rows include generic skill-discovery gap prose or an explicit missing-skill
  marker
- WHEN `di-effect repo opportunity skill-scan` mines retained execution evidence
- THEN the scanner MUST parse a bounded recent Chronicle row window through canonical JSONL helpers
- AND it MUST project only compact text-bearing Chronicle fields before classifying skill evidence
- AND it MUST NOT reconstruct the full Chronicle JSONL stream as a prompt-sized text document

### Requirement: Skill Opportunity Evidence Mining Is Bounded And Taxonomic

Skill opportunity discovery MUST mine bounded runtime evidence into stable opportunity categories
without creating new skill subjects from generic discovery-loop prose.

#### Scenario: Chronicle discovery gap evidence remains evaluative

- GIVEN recent Chronicle evidence says new skill discovery, skill opportunity discovery, skill
  self-discovery, or equivalent Chinese operating-language phrases
- AND the evidence does not name an explicit missing skill candidate
- WHEN `di-effect repo opportunity skill-scan` mines retained execution evidence
- THEN the report MUST include a `meta_skill_evidence` row with category `evidence_meta_skill`
- AND the row MUST classify the signal as the bounded `evaluate` meta-skill family

#### Scenario: Chronicle explicit missing-skill evidence remains a candidate

- GIVEN recent Chronicle evidence uses an explicit missing-skill marker with a bare unknown skill
  name
- WHEN `di-effect repo opportunity skill-scan` mines retained execution evidence
- THEN the scanner MUST normalize the candidate with the repo skill namespace when appropriate
- AND the report MUST include an `unmapped_skill_invocation` row with category `evidence_new_skill`
