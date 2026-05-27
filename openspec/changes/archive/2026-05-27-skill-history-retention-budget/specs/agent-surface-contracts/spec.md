# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Subject-Owned Skill Portfolio Contract

Tracked repository skills MUST be governed by one machine-readable subject-owned activation contract
that declares each active skill's subject, operation, authority, lifecycle, composition edges, and
compatibility aliases for retired skill names.

#### Scenario: skill opportunity history remains bounded

- GIVEN `di-effect repo opportunity skill-scan` writes a timestamped opportunity history snapshot
- WHEN it writes a new `opportunities_*.json` snapshot
- THEN it MUST retain only the bounded recent same-stem opportunity snapshot window
- AND it MUST NOT delete other history stems or unrelated runtime evidence

#### Scenario: historical skill evidence reads bounded snapshots

- GIVEN retained skill opportunity history snapshots exist under `var/artifacts/skills/history/`
- WHEN `di-effect repo opportunity skill-scan` mines historical skill evidence
- THEN it MUST read only the bounded recent opportunity snapshot window
- AND older snapshots outside that window MUST NOT create current live opportunities
