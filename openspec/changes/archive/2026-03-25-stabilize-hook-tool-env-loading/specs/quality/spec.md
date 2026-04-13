# Delta for Quality

______________________________________________________________________

## ADDED Requirements

### Requirement: Docker-Backed Hook Lanes Resolve Canonical Tools Env

Docker-backed git hook lanes MUST resolve the canonical repository tools env file before
any Docker Compose command needed to inspect, start, or execute the gate service.

#### Scenario: Local tools env overlay is available

- GIVEN `.config/env/tools/.env.tools.local` exists
- WHEN `pre-commit` or `pre-push` builds its Docker Compose command
- THEN the hook MUST pass that file as the compose env source
- AND the gate MUST use the tracked local overlay values for compose interpolation

#### Scenario: Tracked example defaults provide the fallback

- GIVEN `.config/env/tools/.env.tools.local` is absent
- AND `.config/env/tools/.env.tools.example` exists
- WHEN the hook builds its Docker Compose command
- THEN the hook MUST fall back to the tracked example env file
- AND contributors MUST NOT need to export tracked autonomy defaults into the process environment

#### Scenario: Compose subcommands reuse one resolved env source

- GIVEN a hook needs to run `docker compose ps`, `docker compose up`, and `docker compose exec`
- WHEN it builds those commands from the shared compose command helper
- THEN each command MUST use the same resolved canonical env file
- AND setup hints emitted by the hook MUST reference the same env-loading contract
