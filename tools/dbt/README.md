# dbt Tooling

Purpose: local dbt project surface for model, seed, and profile validation.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.dbt.yml`](docker-compose.dbt.yml)
- Project config: [`dbt_project.yml`](dbt_project.yml), [`profiles.yml`](profiles.yml)
- Example model: [`models/factor_daily.sql`](models/factor_daily.sql)
- Example seed: [`seeds/a_share_daily.csv`](seeds/a_share_daily.csv)
- Container runtime command: `di-effect tools dbt run`

---

## Start

```bash
di-effect tools stacks up dbt
```

---

## Stop

```bash
di-effect tools stacks down dbt
```

---

## State

- `var/tools/dbt/`

---

## Notes

- Use this stack for dbt-specific checks rather than as part of the default repository proof lane.
