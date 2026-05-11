# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Collaboration Profiles Use Registered Command-Plane Guards

Shared-worktree collaboration profiles MUST express commit-time guardrails through registered
command-plane checks rather than a retired universal-gate entrypoint.

#### Scenario: interactive and unattended profiles start with skill activation

- GIVEN the tracked interactive and unattended collaboration profiles
- WHEN pre-commit command contracts are validated
- THEN the first pre-commit command MUST be
  `di-effect control-plane check skill-activation --working-tree-scope`
- AND the profile MUST retain changed-only module-layout and private-import checks after that
  skill-activation proof
