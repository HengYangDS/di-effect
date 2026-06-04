## ADDED Requirements

### Requirement: Profile Repair Plan Command Is Read Only

Repository OpenSpec validation tooling MUST expose a read-only profile repair plan command that
materializes profile repair candidates into review artifacts without mutating OpenSpec owner
surfaces.

#### Scenario: command emits complete JSON and bounded Markdown

- GIVEN routing-signal evidence contains profile repair candidates
- WHEN an operator runs `di-effect repo openspec profile-repair plan`
- THEN the command MUST write a JSON plan containing the full candidate queue
- AND the command MUST write a bounded Markdown review summary
- AND each candidate MUST identify the SSOT path and next review step

#### Scenario: warning-only gates do not fail historical pressure

- GIVEN profile repair candidates include high-history pressure or unused declared facet axes
- WHEN the profile repair plan command evaluates warning gates
- THEN the command MUST report warning entries in the plan payload
- AND it MUST NOT fail solely because historical pressure or unused-axis warnings exist

#### Scenario: active pressure stays visible

- GIVEN active OpenSpec proposal history introduces profile pressure
- WHEN the profile repair plan command evaluates warning gates
- THEN the command MUST report an active-pressure warning
- AND the warning MUST preserve the related candidate evidence for review
