## ADDED Requirements

### Requirement: MCP OpenSpec Command Can Execute End-to-End
The AI Assistant MUST be able to invoke OpenSpec commands through MCP and receive structured results without manual slash-command intervention.

#### Scenario: Assistant invokes OpenSpec and receives a successful response
- **WHEN** the assistant calls `openspec_cli` with `["list"]`
- **THEN** the MCP server returns `ok=true` with command output
