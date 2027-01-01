# Tools

Compose files of the five local service stacks that the `services` session starts and the service
tests talk to, and the Dockerfile of the gateway image. Nothing else lives here.

---

## Stacks

- [Integration stack](integration/README.md): Postgres, MySQL, Redis, RabbitMQ and Kafka (Redpanda)
  for the service tests and for local runs of the examples. DolphinDB starts with the Compose
  profile `heavy`.
- [OpenMetadata stack](openmetadata/docker-compose.openmetadata.yml): OpenMetadata 2.1.1 with its
  MySQL and Elasticsearch, the catalog that receives the governance package's tables and OpenLineage
  events.
- [Collector stack](observability/docker-compose.collector.yml): the OpenTelemetry Collector, which
  receives OTLP over HTTP and writes every span and metric to a file.
- [Gateway stack](gateway/docker-compose.gateway.yml): the gateway service image built from the
  workspace by [gateway/Dockerfile](gateway/Dockerfile), serving the HTTP edge over TLS with a
  policy list file, a certificate and key and an audit database.
- [Governance stack](governance/README.md): Zitadel v4.23.2 with its Postgres database for the
  governance-chain acceptance; the first instance writes the administrator personal access token
  into a mounted bootstrap directory.

The integration stack's README gives its start and stop commands. The OpenMetadata and Collector
stacks need the variables that the service tests set (see Env), and `nox -s services` starts them.

---

## Proof

`nox -s services` needs a Docker daemon. It starts each stack as a Compose project of its own on
free host ports, runs `tests/services/connectors`, `tests/services/e2e` and
`tests/services/telemetry` against them and removes the projects afterwards. The service tests
run by hand and in the weekly scheduled check on this host (DR-0111); the proof does not run them,
and the paths named below stay manual.
`nox -s services -- tests/services/heavy` starts the integration stack with DolphinDB and runs the
tests under that path; `nox -s services -- tests/services/openmetadata` starts the OpenMetadata
stack and runs its tests; `nox -s services -- tests/services/gateway` builds the gateway image,
starts the gateway stack and runs its test; `nox -s services -- tests/services/governance` starts
the Zitadel stack and runs the governance-chain test; `nox -s services --
tests/services/heavy/test_governance_provisions.py` starts DolphinDB and OpenMetadata and runs the
team-provisions test against them and the OrbStack Kubernetes cluster.

---

## Env

- The integration stack reads [`integration/integration.env`](integration/integration.env) through
  `--env-file`: throwaway local credentials, database names and default host ports. The service
  tests and the quant daily example read the same file. A variable set in the calling environment
  wins over the file.
- The OpenMetadata, Collector and Gateway stacks read no env file. The service tests' fixtures set
  their variables: free ports for `DI_EFFECT_IT_OPENMETADATA_PORT`,
  `DI_EFFECT_IT_COLLECTOR_PORT`, `DI_EFFECT_IT_COLLECTOR_HEALTH_PORT` and
  `DI_EFFECT_IT_GATEWAY_PORT`, a password generated for the run for
  `DI_EFFECT_IT_OPENMETADATA_DB_ROOT_PASSWORD`, the run's output directory for
  `DI_EFFECT_IT_COLLECTOR_OUTPUT`, and for the gateway stack the directory holding `policy.json`,
  `cert.pem` and `key.pem` for `DI_EFFECT_IT_GATEWAY_CONFIG`, the issuer URL for
  `DI_EFFECT_IT_GATEWAY_ISSUER` and the audience for `DI_EFFECT_IT_GATEWAY_AUDIENCE`. For the
  governance stack the fixture sets a free port for `DI_EFFECT_IT_ZITADEL_PORT`, the run's
  bootstrap directory for `DI_EFFECT_IT_ZITADEL_BOOTSTRAP`, a password generated for the run for
  `DI_EFFECT_IT_ZITADEL_DB_PASSWORD` and the 32-character master key for
  `DI_EFFECT_IT_ZITADEL_MASTERKEY`.

---

## State

- The data lives in named volumes of each Compose project; `down --volumes` removes it. The
  gateway stack keeps its audit database in the named volume `gateway-audit`.
- No service mounts a directory of the repository. The Collector writes only into the directory that
  its caller mounts as `DI_EFFECT_IT_COLLECTOR_OUTPUT`; the governance stack writes the
  administrator token into the directory that its caller mounts as
  `DI_EFFECT_IT_ZITADEL_BOOTSTRAP`.
- Every port is published on `127.0.0.1` only.
