# Delta for Agentic

## ADDED Requirements

### Requirement: Codex OpenSpec Skills Reuse Official Workflow Assets

Codex-facing OpenSpec workflow assets MUST reuse the official generated OpenSpec skills before adding repository-local guidance.

#### Scenario: Codex skills are initialized from OpenSpec

- GIVEN a maintainer enables Codex integration for OpenSpec
- WHEN they run `openspec init --tools codex`
- THEN the repository MUST receive the official `openspec-propose`, `openspec-apply-change`, `openspec-archive-change`, and `openspec-explore` skills
- AND contributors use those skills as the default propose/apply/archive/explore entry points

#### Scenario: Repository guidance extends official skill behavior

- GIVEN repository documentation describes Codex OpenSpec workflows
- WHEN it references propose, apply, archive, or explore behavior
- THEN it MUST anchor that guidance on the generated official skills
- AND any extra repository checks are described as extensions rather than replacements
