# Integration Stack

Postgres, MySQL, Redis, RabbitMQ and Kafka (Redpanda) for the service tests and for local runs of
the examples. DolphinDB starts with the Compose profile `heavy`.

---

## Files

- [`docker-compose.integration.yml`](docker-compose.integration.yml): the services, their
  healthchecks and their named volumes.
- [`integration.env`](integration.env): throwaway local credentials, database names and default
  host ports.

---

## Start

From the repository root:

```bash
docker compose --env-file tools/integration/integration.env -f tools/integration/docker-compose.integration.yml up -d --wait
```

`--wait` returns when every service accepts work. Add `--profile heavy` for DolphinDB.

Every port is published on `127.0.0.1` only. A variable set in the calling environment wins over
the env file, so a host port that is taken is replaced in front of the command, for example
`DI_EFFECT_IT_POSTGRES_PORT=55432 docker compose …`.

---

## Stop

```bash
docker compose --env-file tools/integration/integration.env -f tools/integration/docker-compose.integration.yml --profile heavy down --volumes
```

The data lives in named volumes of the Compose project; `--volumes` removes it.

---

## Proof

`nox -s services` starts this stack as a Compose project of its own on free host ports, runs
`tests/services/connectors` and `tests/services/e2e` against it and removes it afterwards.
`nox -s services -- tests/services/heavy` does the same with DolphinDB.
