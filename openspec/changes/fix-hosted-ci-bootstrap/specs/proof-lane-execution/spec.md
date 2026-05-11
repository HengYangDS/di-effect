# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Hosted MCP-Sensitive Proof Lanes Use Runner-Safe Repo-Local Smoke

Hosted GitHub and GitLab policy lanes MUST prepare MCP service evidence with the repo-local MCP
smoke command before policy gates inspect service evidence.

#### Scenario: hosted policy lanes avoid Docker-only OpenSpec smoke in slim runners

- GIVEN a hosted policy lane evaluates a diff that touches OpenSpec or MCP-sensitive repository
  surfaces
- WHEN the lane prepares MCP service evidence
- THEN it MUST run `di-effect workspace mcp sync-local-clients --ensure-venv`
- AND it MUST run `di-effect workspace mcp smoke --mcp-config .ai/mcp/mcp.json --ensure-venv`
- AND it MUST NOT depend on Docker-backed OpenSpec container smoke inside the slim hosted policy
  runner
