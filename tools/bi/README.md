# BI Tooling

Purpose: local BI stacks for exploratory dashboard validation with Metabase and Superset.

Registry posture: `exploratory` tier, `manual` proof lane, opt-in only.

---

## Files

- Metabase compose: [`docker-compose.metabase.yml`](docker-compose.metabase.yml)
- Superset compose: [`docker-compose.superset.yml`](docker-compose.superset.yml)
- Superset runtime command: `di-effect tools bi superset run`

---

## Start

```bash
di-effect tools stacks up bi --variant superset
di-effect tools stacks up bi --variant metabase
```

---

## Stop

```bash
di-effect tools stacks down bi --variant superset
di-effect tools stacks down bi --variant metabase
```

---

## State

- `var/tools/bi/superset/`
- `var/tools/bi/metabase/`

---

## Notes

- Keep BI experiments out of the default path; promote only after repeatable proof exists.
