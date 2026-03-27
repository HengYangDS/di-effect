# Prefect Tooling

Purpose: local Prefect stack for flow orchestration experiments and worker validation.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.prefect.yml`](docker-compose.prefect.yml)
- Example flow: [`flows/quant_daily_flow.py`](flows/quant_daily_flow.py)
- Helper scripts: [`scripts/run_prefect_server.sh`](scripts/run_prefect_server.sh), [`scripts/run_prefect_worker.sh`](scripts/run_prefect_worker.sh)

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/prefect/docker-compose.prefect.yml up -d
```

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/prefect/docker-compose.prefect.yml down
```

---

## State

- `var/tools/prefect/`

---

## Notes

- Use this stack for Prefect-specific validation only; it is not part of the default repository proof lane.
