# Tools

Compose files of the two local service stacks that the `services` session starts and the service
tests talk to. Nothing else lives here.

---

## Stacks

- [Integration stack](integration/README.md): Postgres, MySQL, Redis, RabbitMQ and Kafka (Redpanda)
  for the service tests and for local runs of the examples. DolphinDB starts with the Compose
  profile `heavy`.
- [Lineage stack](lineage/README.md): Marquez and its database, the server that receives the
  OpenLineage run events the governance package emits.

Each README gives the start command and the stop command.

---

## Proof

`nox -s services` needs a Docker daemon. It starts each stack as a Compose project of its own on
free host ports, runs `tests/services/connectors`, `tests/services/e2e` and
`tests/services/lineage` against them and removes the projects afterwards.
`nox -s services -- tests/services/heavy` starts the integration stack with DolphinDB and runs the
tests under that path.

---

## Env

- The integration stack reads [`integration/integration.env`](integration/integration.env) through
  `--env-file`: throwaway local credentials, database names and default host ports. The service
  tests and the quant daily example read the same file. A variable set in the calling environment
  wins over the file.
- The lineage stack reads no env file. Its one variable, `DI_EFFECT_IT_MARQUEZ_PORT`, moves the
  host port of the Marquez API from the default `5000`.

---

## State

- The data lives in named volumes of each Compose project; `down --volumes` removes it.
- No service mounts a directory of the repository, so a running stack writes nothing into the tree.
- Every port is published on `127.0.0.1` only.
