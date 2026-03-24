# Delta for Agentic

---

## ADDED Requirements

### Requirement: Codex OpenSpec Workflow Reuses Official Bridge Assets

Codex-facing OpenSpec workflow execution MUST reuse the official generated local bridge assets before adding repository-local guidance.

#### Scenario: Codex skills are initialized from OpenSpec

- GIVEN a maintainer enables Codex integration for OpenSpec
- WHEN they run `openspec init --tools codex`
- THEN the local workspace MUST receive the official `openspec-propose`, `openspec-apply-change`, `openspec-archive-change`, and `openspec-explore` skills under `.codex/skills/`
- AND contributors use those generated assets as the default Codex propose/apply/archive/explore bridge

#### Scenario: Repository guidance extends official skill behavior

- GIVEN repository documentation describes Codex OpenSpec workflows
- WHEN it references propose, apply, archive, or explore behavior
- THEN it MUST anchor that guidance on the generated official local bridge plus the CLI artifact graph
- AND any tracked repository guidance under `skills/` is described as an extension rather than a replacement
