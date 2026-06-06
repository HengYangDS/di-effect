## ADDED Requirements

### Requirement: Active Examples Governance Docs Use Stable Role Filenames

Active examples governance documents MUST use stable role-based filenames instead of temporal state
labels.

#### Scenario: examples governance document avoids temporal state filename

- GIVEN an active examples document owns catalog authority, closed issues, or follow-up governance
- WHEN semantic naming evaluates repository filenames
- THEN the document filename MUST describe the durable role it owns
- AND temporal tokens such as `current` MUST NOT appear in the active filename.
