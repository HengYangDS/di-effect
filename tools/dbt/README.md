# dbt Tooling

Purpose: local dbt project surface for model, seed, and profile validation.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.dbt.yml`](docker-compose.dbt.yml)
- Project config: [`dbt_project.yml`](dbt_project.yml), [`profiles.yml`](profiles.yml)
- Example model: [`models/factor_daily.sql`](models/factor_daily.sql)
- Example seed: [`seeds/a_share_daily.csv`](seeds/a_share_daily.csv)
- Helper script: [`scripts/run_dbt.sh`](scripts/run_dbt.sh)

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/dbt/docker-compose.dbt.yml up -d
```

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/dbt/docker-compose.dbt.yml down
```

---

## State

- `var/tools/dbt/`

---

## Notes

- Use this stack for dbt-specific checks rather than as part of the default repository proof lane.
