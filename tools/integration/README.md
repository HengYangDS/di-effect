# Integration Tooling

Purpose: shared dependency stack for integration tests and cross-service local validation.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.integration.yml`](docker-compose.integration.yml)
- Bootstrap helpers: [`scripts/bootstrap_dolphindb.sh`](scripts/bootstrap_dolphindb.sh), [`scripts/bootstrap_mysql.sh`](scripts/bootstrap_mysql.sh)

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/integration/docker-compose.integration.yml up -d
```

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/integration/docker-compose.integration.yml down
```

---

## State

- `var/tools/integration/`

---

## Notes

- This stack is the shared substrate for integration scenarios, not a default-path repository runtime.
