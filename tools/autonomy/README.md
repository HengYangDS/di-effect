# Autonomy Runtime (Docker-first)

Docker-first runtime substrate for unattended autonomy scheduling.

## What it provides

- Explicit service lifecycle (`start|stop|restart|status|doctor`) through
  `scripts/maintenance/manage_autonomy_runtime.py`.
- Runtime mode strategy: `auto` (prefer Docker, fallback to local), `docker`, `local`.
- Container UX tools: `tmux`, `jq`, `ripgrep`, `fd`, `yq`.
- CI-parity helper inside container: `autonomy-ci-parity [fast|full]` (prefers `just` if
  available).
- CI emulation helper inside container: `autonomy-ci-emulators [check|github|gitlab|both]`.
- Installed CI tools in image: `act`, `gitlab-ci-local`, `actionlint`, `bun`.
- Installed type gates in image (via dev requirements): `mypy` + `ty`.

---

## Compose Stack

- Compose file: `tools/autonomy/docker-compose.autonomy-dev.yml`
- Image: `tools/autonomy/Dockerfile`
- Entrypoint/scripts: `tools/autonomy/scripts/*`

---

## Commands

```bash
# Docker-first auto mode
python -m scripts.maintenance.manage_autonomy_runtime start --runtime auto
python -m scripts.maintenance.manage_autonomy_runtime status --runtime auto --require-running --require-healthy
python -m scripts.maintenance.manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy --require-orphan-free --require-ci-emulation
python -m scripts.maintenance.manage_autonomy_runtime stop --runtime auto
```

```bash
# Attach tmux dashboard inside running container
docker exec -it di-effect-autonomy-runtime autonomy-tmux

# Run local CI-parity lane inside container
docker exec -it di-effect-autonomy-runtime autonomy-ci-parity fast

# Check act + gitlab-ci-local readiness in container
docker exec -it di-effect-autonomy-runtime autonomy-ci-emulators check

# Execute both emulator lanes in container
docker exec -it di-effect-autonomy-runtime autonomy-ci-emulators both

# Optional: run only act in dry-run mode (default workflow: .config/ci/act.local.yml)
docker exec -it di-effect-autonomy-runtime autonomy-ci-emulators github --act-dry-run

# Optional: list local GitLab jobs (default pipeline: .config/ci/gitlab-ci.local.yml)
docker exec -it di-effect-autonomy-runtime autonomy-ci-emulators gitlab --gitlab-list-jobs

# Run both local multi-version tox matrix lanes (py36-py313)
docker exec -it di-effect-autonomy-runtime autonomy-ci-emulators both --act-workflow .config/ci/act.local.matrix.yml --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml
```

---

## Notes

- `manage_autonomy_runtime --runtime auto` falls back to local runtime when Docker daemon or
  compose is unavailable.
- Compose mounts `/var/run/docker.sock` into runtime container so `act` and
  `gitlab-ci-local` can run against host Docker daemon.
- `manage_autonomy_runtime doctor --runtime auto --require-ci-emulation` enforces CI emulator
  readiness (`act`, `gitlab-ci-local`, docker socket access) when docker runtime is running.
- Doctor report also exposes `docker_ci_toolchain.type_gates_ready` (`mypy` + `ty`) for runtime
  toolchain observability.
- Startup registration actions (`enable-startup`, `disable-startup`, `startup-status`) are host
  local controls and are delegated to `manage_autonomy_service`.
- Legacy Windows scheduled tasks (`di-effect-autonomous-*`) are outside the canonical runtime path.
  `manage_autonomy_service doctor` and `manage_autonomy_runtime doctor --require-orphan-free` flag
  them, and recover flow attempts cleanup. Use
  `python -m scripts.maintenance.schedule_autonomous_evolve --check` and `--remove` for migration
  cleanup only.
