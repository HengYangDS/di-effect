# Delta for kernel

---

## ADDED Requirements

### Requirement: Gate A Profiles Are Statically Explainable

The kernel command plane MUST provide a static explanation surface for Gate A transition profiles so
users and agents can inspect profile-to-pack selection, proof and evidence declarations, and
unsupported runtime actions before executing observe or advise runtime commands.

#### Scenario: external governance profile explanation is execution-free

- GIVEN an external governance profile JSON file exists
- WHEN `di-effect repo transition explain-profile --profile <profile.json>` is invoked
- THEN the command MUST load the profile through the governance-owned profile loader
- AND it MUST project the profile into the shared transition profile contract
- AND it MUST identify the selected governance pack and current runtime posture
- AND it MUST NOT scan files, execute proof commands, write evidence, write Chronicle rows, publish
  projections, mutate the target project, or persist provider state

#### Scenario: profile explanation reports diagnostics and unsupported actions

- GIVEN an external governance profile declares subjects, proof commands, evidence sinks, mode, or
  allowed interventions
- WHEN the static explanation payload is emitted
- THEN the payload MUST include schema version, profile kind, profile id, rail, mode, subject refs,
  proof ids, command refs, evidence sink refs, selected pack id, diagnostics, and unsupported
  actions
- AND unsupported mutation, block, auto, rollback, provider execution, and provider persistence MUST
  remain explicit until follow-up governed runtime changes implement them
