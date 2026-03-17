# Agentic Toolchain Runtime Stack

- **Status**: Transitional
- **Last Updated**: 2026-03-17
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Define the Docker-first runtime surface for external tool adapters so the plan has executable
infrastructure, not only tool-selection narrative.

---
## Canonical Override

This file includes migration-era runtime entries. For current target state, use:

- `docs/local-first-decoupling-blueprint/02_TARGET_END_STATE_PERFECT_DESIGN.md`
- `docs/local-first-decoupling-blueprint/03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md`

---

## Runtime Surface

- Compose stack: `tools/agentic/docker-compose.agentic-tools.yml`
- Image build source: `tools/agentic/Dockerfile`
- Image matrix:
  - `di-effect-agentic-openspec:local`
  - `di-effect-agentic-specfact:local` (optional)
  - `di-effect-agentic-legacy:local` (temporary migration image)
- Environment source: `.config/env/tools/.env.tools.local`
- Boundary rule: autonomy runtime image and agentic toolchain images are decoupled.
- Guard rule: agentic runtime must not import autonomy scripts or autonomy-only compose env keys.

---

## Tool Runtime Matrix

| Capability               | Tool Surface               | Runtime Installation Source                         | Runtime Command                | Healthcheck                                           |
| ------------------------ | -------------------------- | --------------------------------------------------- | ------------------------------ | ----------------------------------------------------- |
| Design governance        | OpenSpec                   | npm package `@fission-ai/openspec`                  | `openspec`                     | `openspec --version`                                  |
| Task orchestration       | Provider workflow adapters | repository scripts plus provider APIs               | `python -m scripts.run...`     | workflow preflight + provider readiness gates         |
| Work-package execution   | Git worktree scripts       | repository-native scripts                           | `python -m scripts.run...`     | package isolation and no-overlap checks               |
| Drift adapter (optional) | SpecFact                   | `DI_EFFECT_SPECFACT_PIP_REF` (pip reference)        | `specfact`                     | required only when `DI_EFFECT_SPECFACT_REQUIRED=true` |
| Legacy adapter (optional)| legacy migration binaries  | migration-specific install reference (stage-bound)   | implementation-specific command | migration window only                                 |

---

## Version Pins

- `DI_EFFECT_AGENTIC_OPENSPEC_VERSION` (default: `1.2.0`)
- `DI_EFFECT_SPECFACT_PIP_REF` (default: empty)
- `DI_EFFECT_SPECFACT_REQUIRED` (default: `false`)
- Legacy adapter version pins are migration-only and must be removed after cutover acceptance.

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

## Legacy Adapter Policy

- Any legacy adapter coordinates must stay externalized in env/config and never become hardcoded
  process truth.
- Legacy adapters run only inside migration windows with explicit deprecation markers.
- After migration acceptance, legacy adapter binaries and variables must be removed.

---

## Execution Contract

1. Build and start stack with Docker env file.
1. Verify service health for `openspec` and provider-bound workflow adapters.
1. Enable optional adapters only when install references are provided and validated.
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
  -f tools/agentic/docker-compose.agentic-tools.yml exec specfact specfact --help
```

---

## Acceptance Criteria

- Runtime stack exists in-repo and is Docker-first.
- Core external tool CLIs are installed in deterministic per-tool image builds.
- Healthchecks fail on missing required tools.
- Optional adapter paths are explicit, bounded, and policy-controlled.
