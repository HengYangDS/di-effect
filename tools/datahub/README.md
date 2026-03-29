# DataHub Tooling

Purpose: local DataHub stack for catalog and metadata experiments.

Registry posture: `exploratory` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.datahub.yml`](docker-compose.datahub.yml)
- Runtime config: [`user.props`](user.props)

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/datahub/docker-compose.datahub.yml up -d
```

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/datahub/docker-compose.datahub.yml down
```

---

## State

- `var/tools/datahub/`

---

## Notes

- Keep this stack exploratory until recurring proof and operator paths are wired into repo lanes.
- Keep the Confluent trio on the official `confluentinc/*` images for the pinned
  `7.9.2` quickstart runtime; some third-party mirrors do not publish the full
  set consistently.

- If retained bind-mount state under `var/tools/datahub/` comes from an
  incompatible older runtime, back it up and reinitialize the affected
  directories before retrying the stack bring-up.
