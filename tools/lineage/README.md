# Lineage Tooling

Purpose: local Marquez and OpenLineage surface for lineage validation.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.marquez.yml`](docker-compose.marquez.yml)
- Runtime config: [`marquez.yml`](marquez.yml)
- Emitter helper: [`scripts/emit_openlineage.py`](scripts/emit_openlineage.py)

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/lineage/docker-compose.marquez.yml up -d
```

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/lineage/docker-compose.marquez.yml down
```

---

## State

- `var/tools/lineage/`

---

## Notes

- Use this stack for lineage-specific checks and demos; it is intentionally outside the default proof lane.
