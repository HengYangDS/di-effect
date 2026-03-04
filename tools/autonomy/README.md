# Autonomy Runtime (Docker-first)

Docker-first runtime substrate for unattended autonomy scheduling.

## What it provides

- Explicit service lifecycle (`start|stop|restart|status|doctor`) through
  `scripts/maintenance/manage_autonomy_runtime.py`.
- Runtime mode strategy: `auto` (prefer Docker, fallback to local), `docker`, `local`.
- Container UX tools: `tmux`, `jq`, `ripgrep`.
- CI-parity helper inside container: `autonomy-ci-parity [fast|full]` (prefers `just` if
  available).
- Local CI emulators can be invoked from inside container:
  `python -m scripts.run.run_act` and `python -m scripts.run.run_gitlab_ci_local`.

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
python -m scripts.maintenance.manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy --require-orphan-free
python -m scripts.maintenance.manage_autonomy_runtime stop --runtime auto
```

```bash
# Attach tmux dashboard inside running container
docker exec -it di-effect-autonomy-runtime autonomy-tmux

# Run local CI-parity lane inside container
docker exec -it di-effect-autonomy-runtime autonomy-ci-parity fast
```

---

## Notes

- `manage_autonomy_runtime --runtime auto` falls back to local runtime when Docker daemon or
  compose is unavailable.
- Startup registration actions (`enable-startup`, `disable-startup`, `startup-status`) are host
  local controls and are delegated to `manage_autonomy_service`.
- Legacy Windows scheduled tasks (`di-effect-autonomous-*`) are outside the canonical runtime path.
  `manage_autonomy_service doctor` and `manage_autonomy_runtime doctor --require-orphan-free` flag
  them, and recover flow attempts cleanup. Use
  `python -m scripts.maintenance.schedule_autonomous_evolve --check` and `--remove` for migration
  cleanup only.
