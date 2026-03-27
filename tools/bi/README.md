# BI Tooling

Purpose: local BI stacks for exploratory dashboard validation with Metabase and Superset.

Registry posture: `exploratory` tier, `manual` proof lane, opt-in only.

---

## Files

- Metabase compose: [`docker-compose.metabase.yml`](docker-compose.metabase.yml)
- Superset compose: [`docker-compose.superset.yml`](docker-compose.superset.yml)
- Helper script: [`scripts/run_superset.sh`](scripts/run_superset.sh)

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/bi/docker-compose.superset.yml up -d
docker compose --env-file .config/env/tools/.env.tools.local -f tools/bi/docker-compose.metabase.yml up -d
```

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/bi/docker-compose.superset.yml down
docker compose --env-file .config/env/tools/.env.tools.local -f tools/bi/docker-compose.metabase.yml down
```

---

## State

- `var/tools/bi/superset/`
- `var/tools/bi/metabase/`

---

## Notes

- Keep BI experiments out of the default path; promote only after repeatable proof exists.
