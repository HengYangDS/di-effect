# Monitoring Tooling

Purpose: local monitoring stack for Prometheus, Grafana, and runtime health dashboards.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.monitoring.yml`](docker-compose.monitoring.yml)
- Prometheus config: [`prometheus.yml`](prometheus.yml)
- Grafana dashboards: [`grafana/dashboards/`](grafana/dashboards)
- Grafana datasource config:
  [`grafana/datasources/datasource.yml`](grafana/datasources/datasource.yml)

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/monitoring/docker-compose.monitoring.yml up -d
```

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/monitoring/docker-compose.monitoring.yml down
```

---

## State

- `var/tools/monitoring/`

---

## Notes

- Keep dashboard and alerting validation explicit; monitoring remains an opt-in proof surface.
