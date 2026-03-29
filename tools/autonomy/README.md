# Autonomy Runtime (Docker-only)

Docker-only runtime substrate for unattended autonomy scheduling.

---

## What it provides

- Explicit service lifecycle (`start|stop|restart|status|doctor`) through
  [`scripts/maintenance/manage_autonomy_runtime.py`](../../scripts/maintenance/manage_autonomy_runtime.py).

- Runtime mode strategy: `auto` (Docker required) and `docker` (explicit).
- Container UX tools: `tmux`, `jq`, `ripgrep`, `fd`, `yq`.
- CI-parity helper inside container: `autonomy-ci-parity [fast|full]` (prefers `just` if
  available).

- CI emulation helper inside container: `autonomy-ci-emulators [check|github|gitlab|both]`.
- Installed CI tools in image: `act`, `gitlab-ci-local`, `actionlint`, `bun`.
- Installed type gates in image (via dev requirements): `mypy` + `ty`.
- Dedicated external tool runtime images are defined in [`tools/agentic/README.md`](../agentic/README.md); autonomy runtime
  remains focused on scheduler and gate execution.

- Runtime entrypoint can auto-start Temporal stack and enforce Temporal doctor before scheduler
  loop when temporal primary dispatch is enabled.

---

## Compose Stack

- Canonical compose path / project name defaults live in
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py).

- Canonical autonomy gate image is derived from tracked compose assets via
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_compose_metadata.py`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_compose_metadata.py).

- `justfile` reads those values through
  `python -m di_effect_tooling.repo.print_tool_stack_default`, so operational commands do not need
  a second hard-coded copy.

- Compose definition: [`tools/autonomy/docker-compose.autonomy-dev.yml`](docker-compose.autonomy-dev.yml)
- Image definition: [`tools/autonomy/Dockerfile`](Dockerfile)
- Services: `runtime`, `gate-dev`, `gate-ci`, `gate-docs`, `gate-security`
- Entrypoint/scripts: [`tools/autonomy/scripts/`](scripts/)

---

## Commands

```bash
# Docker auto mode (Docker required; no local fallback)
python -m scripts.maintenance.manage_autonomy_runtime start --runtime auto
python -m scripts.maintenance.manage_autonomy_runtime status --runtime auto --require-running --require-healthy
python -m scripts.maintenance.manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy --require-orphan-free --require-ci-emulation
python -m scripts.maintenance.manage_autonomy_runtime stop --runtime auto
```

```bash
# Attach tmux dashboard inside runtime service
just autonomy-tmux

# Run local CI-parity lane inside runtime service
just docker-ci-fast

# Check act + gitlab-ci-local readiness in runtime service
just docker-ci-emulators-check

# Execute both emulator lanes in runtime service
just docker-ci-emulators

# Optional: run only act in dry-run mode
just docker-ci-emulators-github-dry-run

# Optional: list local GitLab jobs
just docker-ci-emulators-gitlab-list-jobs

# Run both local multi-version tox matrix lanes (py36-py313)
just docker-ci-emulators-matrix

# Show current autonomy image state
just docker-gate-images

# Manual dangling-image cleanup (project label scoped)
just docker-gate-prune
```

---

## Notes

- `manage_autonomy_runtime --runtime auto` does not fall back to local runtime. If Docker daemon
  or compose is unavailable, action fails.

- Compose mounts `/var/run/docker.sock` into runtime container so `act` and
  `gitlab-ci-local` can run against host Docker daemon.

- `docker-gate-up` and `manage_autonomy_runtime start/restart` both run post-up dangling-image
  cleanup via `scripts.maintenance.prune_autonomy_dangling_images` (scoped to
  `com.docker.compose.project=di-effect-autonomy`).

- `manage_autonomy_runtime doctor --runtime auto --require-ci-emulation` enforces CI emulator
  readiness (`act`, `gitlab-ci-local`, docker socket access) when docker runtime is running.

- Doctor report also exposes `docker_ci_toolchain.type_gates_ready` (`mypy` + `ty`) for runtime
  toolchain observability.

- Host startup registration is not a runtime ownership surface under Docker FIRST policy.
- Windows scheduled tasks (`di-effect-autonomous-*`) are outside the canonical runtime path.
  `manage_autonomy_service doctor` and `manage_autonomy_runtime doctor --require-orphan-free` flag
  them. Use `python -m scripts.maintenance.cleanup_host_runtime_residue --apply` for centralized
  residue cleanup (scheduled tasks + startup registration + local scheduler residues).
