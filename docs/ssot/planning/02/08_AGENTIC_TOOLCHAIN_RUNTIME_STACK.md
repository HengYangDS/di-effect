# Agentic Toolchain Runtime Stack

- **Status**: Active
- **Last Updated**: 2026-03-10
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Define the Docker-first runtime surface for external agentic tools (OpenSpec, TaskMaster AI,
SpecKitty, and optional SpecFact/GSD adapters) so the plan has executable infrastructure, not only
tool-selection narrative.

---

## Runtime Surface

- Compose stack: `tools/agentic/docker-compose.agentic-tools.yml`
- Image build source: `tools/agentic/Dockerfile`
- Image matrix:
  - `di-effect-agentic-openspec:local`
  - `di-effect-agentic-taskmaster:local`
  - `di-effect-agentic-speckitty:local`
  - `di-effect-agentic-specfact:local`
  - `di-effect-agentic-gsd:local`
- Environment source: `.config/env/tools/.env.tools.local`
- Boundary rule: autonomy runtime image and agentic toolchain images are decoupled.
- Guard rule: agentic runtime must not import autonomy scripts or autonomy-only compose env keys.

---

## Tool Runtime Matrix

| Capability               | Tool          | Runtime Installation Source                  | Runtime Command | Healthcheck                                           |
| ------------------------ | ------------- | -------------------------------------------- | --------------- | ----------------------------------------------------- |
| Design governance        | OpenSpec      | npm package `@fission-ai/openspec`           | `openspec`      | `openspec --version`                                  |
| Task orchestration       | TaskMaster AI | npm package `task-master-ai`                 | `task-master`   | `task-master --version`                               |
| Work-package execution   | SpecKitty     | pip package `spec-kitty-cli`                 | `spec-kitty`    | `spec-kitty --version`                                |
| Drift adapter (optional) | SpecFact      | `DI_EFFECT_SPECFACT_PIP_REF` (pip reference) | `specfact`      | required only when `DI_EFFECT_SPECFACT_REQUIRED=true` |
| Plan adapter (optional)  | GSD           | `DI_EFFECT_GSD_PIP_REF` (pip reference)      | `gsd`           | required only when `DI_EFFECT_GSD_REQUIRED=true`      |

---

## Version Pins

- `DI_EFFECT_AGENTIC_OPENSPEC_VERSION` (default: `1.2.0`)
- `DI_EFFECT_AGENTIC_TASKMASTER_VERSION` (default: `0.43.0`)
- `DI_EFFECT_AGENTIC_SPEC_KITTY_VERSION` (default: `1.0.3`)
- `DI_EFFECT_GSD_PIP_REF` (default: empty)
- `DI_EFFECT_GSD_REQUIRED` (default: `false`)

These variables are declared in `.config/env/tools/.env.tools.example` and injected as Docker
build args for deterministic image composition.

---

## SpecFact Adapter Policy

- SpecFact public package coordinates are not hardcoded in repository policy.
- Operators must provide a valid install reference via `DI_EFFECT_SPECFACT_PIP_REF` when enabling
  SpecFact runtime.
- `DI_EFFECT_SPECFACT_REQUIRED=true` turns missing `specfact` binary into a hard healthcheck
  failure.

---

## GSD Adapter Policy

- GSD public package coordinates are not hardcoded in repository policy.
- Operators must provide a valid install reference via `DI_EFFECT_GSD_PIP_REF` when enabling GSD
  runtime.
- `DI_EFFECT_GSD_REQUIRED=true` turns missing `gsd` binary into a hard healthcheck failure.

---

## Execution Contract

1. Build and start stack with Docker env file.
1. Verify service health for `openspec`, `taskmaster`, and `speckitty`.
1. Enable optional `specfact` and/or `gsd` only when install references are provided and
   validated.
1. Attach stack evidence in change notes and stage checkpoint logs for runtime-related stages.

---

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
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec taskmaster task-master --version
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec speckitty spec-kitty --version
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec gsd gsd --help
```

---

## Acceptance Criteria

- Runtime stack exists in-repo and is Docker-first.
- Core external tool CLIs are installed in deterministic per-tool image builds.
- Healthchecks fail on missing required tools.
- Optional SpecFact/GSD paths are explicit, bounded, and policy-controlled.
