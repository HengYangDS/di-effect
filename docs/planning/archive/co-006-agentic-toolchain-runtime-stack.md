# Agentic Toolchain Runtime Stack

- **Status**: Transitional
- **Last Updated**: 2026-03-27
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

## Purpose

Define the Docker-first runtime surface for external tool adapters so the plan has executable
infrastructure, not only tool-selection narrative.

______________________________________________________________________

## Canonical Override

This file includes migration-era runtime entries. For current target state, use:

- [`bp-002-local-first-pluggable-architecture.md`](../../operations/blueprint/bp-002-local-first-pluggable-architecture.md)
- [`bp-004-implementation-program-and-legacy-erasure.md`](../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)

______________________________________________________________________

## Runtime Surface

- Compose stack: [`tools/agentic/docker-compose.agentic-tools.yml`](../../../tools/agentic/docker-compose.agentic-tools.yml)

- Image build source: [`tools/agentic/Dockerfile`](../../../tools/agentic/Dockerfile)

- Image matrix:

  - `di-effect-agentic-openspec:local`

- Environment source: `.config/env/tools/.env.tools.local` (seed from
  [`.config/env/tools/.env.tools.example`](../../../.config/env/tools/.env.tools.example))

- Boundary rule: autonomy runtime image and agentic toolchain images are decoupled.

- Guard rule: agentic runtime must not import autonomy scripts or autonomy-only compose env keys.

______________________________________________________________________

## Tool Runtime Matrix

| Capability             | Tool Surface               | Runtime Installation Source           | Runtime Command            | Healthcheck                                   |
| ---------------------- | -------------------------- | ------------------------------------- | -------------------------- | --------------------------------------------- |
| Design governance      | OpenSpec                   | npm package `@fission-ai/openspec`    | `openspec`                 | `openspec --version`                          |
| Task orchestration     | Provider workflow adapters | repository scripts plus provider APIs | `python -m scripts.run...` | workflow preflight + provider readiness gates |
| Work-package execution | Git worktree scripts       | repository-native scripts             | `python -m scripts.run...` | package isolation and no-overlap checks       |

______________________________________________________________________

## Version Pins

- `DI_EFFECT_AGENTIC_OPENSPEC_VERSION` (default: `1.2.0`)

These variables are declared in
[`.config/env/tools/.env.tools.example`](../../../.config/env/tools/.env.tools.example) and
injected as Docker build args for deterministic image composition.

______________________________________________________________________

## Legacy Adapter Policy

- legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter migration adapters are removed from active runtime stack.
- Any reintroduction must pass architecture review and explicit stage-gate approval.

______________________________________________________________________

## Execution Contract

1. Build and start stack with Docker env file.
1. Verify service health for `openspec` and provider-bound workflow adapters.
1. Attach stack evidence in change notes and stage checkpoint logs for runtime-related stages.

______________________________________________________________________

## Commands

```bash
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml up -d --build
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml ps
```

```bash
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec openspec openspec --version
```

______________________________________________________________________

## Acceptance Criteria

- Runtime stack exists in-repo and is Docker-first.
- Core external tool CLIs are installed in deterministic per-tool image builds.
- Healthchecks fail on missing required tools.
