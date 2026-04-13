# Delta for runtime-readiness

______________________________________________________________________

## ADDED Requirements

### Requirement: YouTrack Smoke Diagnostics Explain Local HTTP Bridge Rejections

MCP smoke diagnostics MUST translate the `mcp-remote` non-HTTPS rejection for YouTrack into an
actionable repo-local readiness hint instead of leaving operators with raw stderr only.

#### Scenario: YouTrack smoke explains trusted local HTTP bridge rejection

- GIVEN `python -m di_effect_tooling.mcp smoke` captures stderr for the `youtrack` server
- AND stderr contains the `mcp-remote` message that non-HTTPS URLs are only allowed for localhost
  or when `--allow-http` is provided
- WHEN the smoke diagnostic layer renders the human-facing failure hint
- THEN the hint MUST explain that the endpoint is a non-local plain HTTP endpoint
- AND it MUST mention `--allow-http` for trusted local Docker hostnames such as
  `host.docker.internal`
- AND it MUST direct the operator to switch `YOUTRACK_MCP_URL` to `https://` or `localhost` when
  `--allow-http` is not intended
- AND it MUST point the operator to the captured stderr log path
