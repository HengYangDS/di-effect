## MODIFIED Requirements

### Requirement: Neutral Skill Interface Contract

Tracked repository skills MUST publish one backend-neutral canonical machine interface that any
supported backend can consume.

#### Scenario: skill proof summary uses authority terminology for primary conflicts

- GIVEN `di-effect repo opportunity skill-proof` renders its Markdown summary
- WHEN it reports activation-contract conflicts among primary skill authorities
- THEN the visible summary label MUST use primary-authority terminology
- AND the machine summary MAY preserve existing stable JSON keys for compatibility until a governed
  schema migration changes them

#### Scenario: relation proof acceptance does not require bare owner wording

- GIVEN `.config/tooling/repo/skill_proofs.toml` includes a `composition_activation` or
  `conflict_resolution` case with acceptance statements
- WHEN skill-scan or skill-proof validates the proof suite
- THEN relation-boundary acceptance MAY satisfy the primary boundary requirement through `primary`
  or `authority` wording
- AND the proof-strength predicate MUST NOT require a bare `owner` token in active proof-surface
  code
