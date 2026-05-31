# Proof Lane Execution Specification Delta

## MODIFIED Requirements

### Requirement: Hosted GitLab Mermaid Browser Bootstrap Is Resource-Bounded

Hosted GitLab Mermaid browser bootstrap MUST preserve changed-only proof selection while avoiding
mandatory full desktop Chromium installation when a smaller headless Chromium package can satisfy
Mermaid render checks.

#### Scenario: tracked installer scripts are registered by config layout

- GIVEN hosted GitLab Mermaid browser bootstrap is represented by a tracked script under
  `.config/ci/scripts`
- WHEN config-layout policy checks evaluate `.config/ci`
- THEN the script MUST be registered in `.config/tooling/repo/config_layout.toml` as an allowed
  script file
- AND the script MUST be covered by required-file inventory when hosted CI depends on it
