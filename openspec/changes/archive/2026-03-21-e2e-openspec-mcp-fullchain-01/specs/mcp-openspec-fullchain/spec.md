# Spec

---

## ADDED Requirements

### Requirement: AI Assistant Can Drive OpenSpec Through MCP End-to-End

The system MUST allow AI Assistant to invoke OpenSpec actions through MCP and produce verifiable change artifacts.

#### Scenario: Assistant creates and validates an OpenSpec change over MCP

- **WHEN** the assistant calls `openspec` to create a change and then validate that change
- **THEN** the change is listed in OpenSpec and validation returns success
