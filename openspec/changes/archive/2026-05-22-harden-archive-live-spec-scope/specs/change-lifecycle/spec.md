# Delta for change-lifecycle

---

## ADDED Requirements

### Requirement: Archive Live Spec Scope Guard

The repository archive closeout path MUST reject live OpenSpec spec edits that do not have a
matching changed delta spec for the same capability.

#### Scenario: archive guard rejects unrelated live capability edits

- GIVEN a checkout changes `openspec/specs/<capability>/spec.md`
- AND no changed delta spec exists at `openspec/changes/**/specs/<capability>/spec.md`
- WHEN `di-effect repo openspec check live-spec-diff` runs
- THEN the command MUST fail
- AND the failure MUST identify the changed live spec path and missing matching delta scope

#### Scenario: archive guard accepts same-capability delta scope

- GIVEN a checkout changes `openspec/specs/<capability>/spec.md`
- AND a changed delta spec exists at `openspec/changes/**/specs/<capability>/spec.md`
- WHEN `di-effect repo openspec check live-spec-diff` runs
- THEN the command MUST accept the live spec change as scoped to the OpenSpec lifecycle change
