# Dagster Tooling

Purpose: local Dagster stack for asset and repository experiments.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.dagster.yml`](docker-compose.dagster.yml)
- Runtime config: [`dagster.yaml`](dagster.yaml), [`workspace.yaml`](workspace.yaml)
- Entrypoint: [`entrypoint.sh`](entrypoint.sh)
- Example repo: [`flows/repo.py`](flows/repo.py)

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/dagster/docker-compose.dagster.yml up -d
```

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/dagster/docker-compose.dagster.yml down
```

---

## State

- `var/tools/dagster/`

---

## Notes

- Keep Dagster-specific validation explicit; this stack is tracked but not part of the default proof lane.
