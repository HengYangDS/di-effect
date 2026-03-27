# DolphinScheduler Tooling

Purpose: local DolphinScheduler stack plus bootstrap and flow registration helpers.

Registry posture: `exploratory` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.dolphinscheduler.yml`](docker-compose.dolphinscheduler.yml)
- Bootstrap helper: [`scripts/bootstrap_admin.py`](scripts/bootstrap_admin.py)
- Example flows: [`flows/quant_daily_register.py`](flows/quant_daily_register.py), [`flows/quant_daily_export.py`](flows/quant_daily_export.py)

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/dolphinscheduler/docker-compose.dolphinscheduler.yml up -d
```

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/dolphinscheduler/docker-compose.dolphinscheduler.yml down
```

---

## State

- `var/tools/dolphinscheduler/`

---

## Notes

- Keep this stack exploratory until repeated proof exists across real repo workflows.
