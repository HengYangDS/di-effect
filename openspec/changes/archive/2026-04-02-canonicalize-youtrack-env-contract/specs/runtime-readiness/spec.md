# Delta for runtime-readiness

______________________________________________________________________

## MODIFIED Requirements

### Requirement: YouTrack Runtime Manager Owns Doctor And Recovery Convergence

The provider status CLI MUST load the tracked work-tracking env overlay by default so readiness,
control-plane lock evaluation, and runtime probes observe one merged repository-local environment
contract.

#### Scenario: provider status CLI loads tracked env overlay by default

- GIVEN an operator runs `python -m scripts.run.run_work_tracking_provider` from a repository checkout
- AND `.config/env/tools/.env.tools.local` MUST contain valid YouTrack runtime values
- WHEN the provider status CLI evaluates readiness or runtime probes
- THEN it MUST load the tracked work-tracking env overlay unless `--no-env-file` is set
- AND control-plane lock evaluation, provider summaries, and runtime probes MUST use that merged environment consistently

#### Scenario: local YouTrack runtime values are canonicalized before readiness checks

- GIVEN the tracked local env contains `DI_EFFECT_YOUTRACK_PORT=8080`
- AND a stale local alias still points `YOUTRACK_MCP_URL` at `http://localhost:8081/mcp`
- AND `YOUTRACK_MCP_AUTH_HEADER` is empty or placeholder-shaped while the token is present
- WHEN repo-local work-tracking readiness helpers normalize the YouTrack env contract
- THEN they MUST canonicalize `DI_EFFECT_YOUTRACK_URL` to `http://localhost:8080`
- AND they MUST canonicalize `YOUTRACK_MCP_URL` to `http://localhost:8080/mcp`
- AND they MUST derive `YOUTRACK_MCP_AUTH_HEADER` from the token when needed
- AND provider status, runtime env overlays, and runtime probes MUST observe the same canonicalized values
