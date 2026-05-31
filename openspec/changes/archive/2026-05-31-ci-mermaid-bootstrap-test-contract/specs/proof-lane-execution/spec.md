# Proof Lane Execution Specification Delta

## MODIFIED Requirements

### Requirement: Hosted GitLab Mermaid Browser Bootstrap Is Resource-Bounded

Hosted GitLab Mermaid browser bootstrap MUST preserve changed-only proof selection while avoiding
mandatory full desktop Chromium installation when a smaller headless Chromium package can satisfy
Mermaid render checks.

#### Scenario: projection tests assert the script boundary

- GIVEN hosted GitLab docs job projection tests validate runtime ordering
- WHEN Mermaid browser bootstrap is represented by a tracked script
- THEN the tests MUST assert that the runtime check precedes the script invocation
- AND they MUST NOT depend on private inline shell markers from the installer body
