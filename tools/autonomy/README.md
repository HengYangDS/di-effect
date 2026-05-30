# Autonomy Runtime (Docker-only)

Docker-only runtime substrate for unattended autonomy scheduling.

---

## What it provides

- Governed single-agent cycle execution through
  [`__main__.py`][implementation-single-agent-runtime].
- Runtime mode strategy: `auto` (Docker required) and `docker` (explicit).
- Container UX tools: `tmux`, `jq`, `ripgrep`, `fd`, `yq`.
- CI parity and emulator lanes run directly through `di-effect ci ...`; no secondary shell alias
  owns those semantics.
- Installed CI tools in image: `act`, `gitlab-ci-local`, `actionlint`, `bun`.
- Installed type gates in image (via dev requirements): `mypy` + `ty`.
- Installed Markdown + hook tooling in image (via dev requirements): `mdformat` + `pre_commit`.
- Dedicated external tool runtime images are defined in
  [`tools/agentic/README.md`](../agentic/README.md); autonomy runtime remains focused on scheduler
  and gate execution.
- Runtime entrypoint can auto-start Temporal stack and enforce Temporal doctor before scheduler loop
  when temporal primary dispatch is enabled.
- Repo-owned local PostgreSQL for the Temporal stack is Docker-managed and persists under
  `var/tools/autonomy/temporal-postgres/`.
- Temporal uses explicit `server + admin-tools + schema` topology rather than the removed
  `auto-setup` image: schema initialization and namespace creation are one-shot admin-tools jobs,
  while CLI probes and namespace/search-attribute convergence execute in `temporal-admin-tools`.

---

## Compose Stack

- Canonical compose path / project name defaults live in
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults`][implementation-tool-stack-defaults].
- Canonical autonomy gate image is derived from tracked compose assets via
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/compose/identity.py`][implementation-tool-stack-identity].
- Public runtime commands read those defaults from the same tooling layer, so operators do not need
  a second hard-coded compose copy.
- Compose definition:
  [`tools/autonomy/docker-compose.autonomy-dev.yml`](docker-compose.autonomy-dev.yml)
- Temporal compose definition:
  [`tools/autonomy/docker-compose.temporal.yml`](docker-compose.temporal.yml)
- Temporal long-lived services: `temporal-postgres`, `temporal`, `temporal-admin-tools`,
  `temporal-ui`, `temporal-worker`.
- Temporal one-shot initialization services: `temporal-schema`, `temporal-create-namespace`.
- Image definition: [`tools/autonomy/Dockerfile`](Dockerfile)
- Services: `runtime`, `gate-dev`, `gate-ci`, `gate-docs`, `gate-security`
- Container projection command: `di-effect repo autonomy container bootstrap`

---

## Commands

```bash
# Docker auto mode (Docker required; no local fallback)
di-effect repo temporal runtime start
di-effect repo temporal runtime status
di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status
di-effect repo temporal runtime stop
```

```bash
# Run local CI-parity lane
di-effect ci pipeline --mode fast

# Check act + gitlab-ci-local readiness
di-effect ci emulation --mode check

# Execute both emulator lanes
di-effect ci emulation --mode both

# Run both local multi-version tox matrix lanes (py312-py314)
di-effect ci emulation --mode both --act-workflow .config/ci/emulators/act.matrix.yml --gitlab-pipeline-file .config/ci/emulators/gitlab.matrix.yml

# Show current autonomy image state
just docker-gate-images

# Manual dangling-image cleanup (project label scoped)
just docker-gate-prune

# Attach a shell in the runtime container
just autonomy-tmux
```

---

## Notes

- `di-effect repo temporal runtime start` does not fall back to a host-native runtime. If Docker
  daemon or compose is unavailable, action fails.
- The canonical local Temporal PostgreSQL path is `var/tools/autonomy/temporal-postgres/`; do not
  replace it with a host-native local PostgreSQL service.
- Compose mounts `/var/run/docker.sock` into runtime container so `act` and `gitlab-ci-local` can
  run against host Docker daemon.
- Image cleanup is exposed through `just docker-gate-prune` and remains scoped to
  `com.docker.compose.project=di-effect-autonomy`.
- `di-effect repo temporal runtime doctor --require-running --require-healthy
  --probe-workflow-status`
  enforces runtime readiness before CI emulator lanes run.
- Gate service healthchecks validate `di-effect repo check runtime dev-toolchain` before checking
  auxiliary binaries, so drifted images fail fast instead of surfacing missing Python tooling late.
- Doctor report also exposes `docker_ci_toolchain.type_gates_ready` (`mypy` + `ty`) for runtime
  toolchain observability.
- Host startup registration is not a runtime ownership surface under Docker FIRST policy.
- Windows scheduled tasks (`di-effect-autonomous-*`) are outside the canonical runtime path.
  `di-effect repo autonomy lifecycle-audit --strict` flags unmanaged process ownership risks. Use
  `di-effect repo cleanup artifacts --apply` for centralized disposable residue cleanup.

[implementation-single-agent-runtime]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent/__main__.py
[implementation-tool-stack-defaults]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py
[implementation-tool-stack-identity]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/compose/identity.py
