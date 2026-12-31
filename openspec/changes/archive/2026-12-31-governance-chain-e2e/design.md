# Design: Governance Chain End-to-End Acceptance

## Context

The governance chain has four parts, each measured by its own probe: the Zitadel
configuration (DR-0106), the three team provisioners (DR-0100 to DR-0102), the gateway service
over TLS with multiple workers (DR-0105, DR-0107) and the append-only audit store (DR-0098,
DR-0099). The retrospective of 2026-12-31 asks for one acceptance of the chain on one host.

## Goals / Non-Goals

- Goal: one Zitadel stack applies the configuration, issues a real machine-user token whose
  claims come from the signature-checked webhook, and the gateway verifies it over HTTPS with
  two workers and writes allow and deny rows that are read back from the audit store.
- Goal: one policy list projects into DolphinDB groups, OpenMetadata teams and Kubernetes
  namespaces, and each provisioner applies them to the real system and is idempotent.
- Non-goal: the human authorization-code login (DR-0104), a production Zitadel deployment, or
  a CI job for the service tests.

## Decisions

- **Zitadel as a Compose stack.** `tools/governance/docker-compose.zitadel.yml` runs
  `pgvector/pgvector:pg17` and `ghcr.io/zitadel/zitadel:v4.23.2` (digests pinned), both
  published on loopback only, with the external port equal to the published host port so the
  issuer is `http://localhost:<port>`. The first instance writes the admin PAT into a mounted
  bootstrap directory and trusts `host.docker.internal` for the claims webhook.
- **Signature-checked webhook in the test.** The test serves the Actions v2 endpoint on every
  interface, reads the target's signing key from the target search response, verifies each
  `Zitadel-Signature` header with `verify_action_signature`, and answers with
  `action_claims_response`. A call whose signature does not verify answers 401.
- **Gateway on the host.** The gateway runs as a subprocess of the test with the
  repository's interpreter, `--workers 2`, `--tls-cert/--tls-key` and `--audit-db`, against
  the Zitadel issuer and the machine user's client id as audience. The test reads the audit
  database with `AuditStore.find` for the machine subject and the org id team.
- **Empty search answer.** Zitadel's proto3 JSON omits an empty repeated field, so a search
  with no match answers no result list. `apply_zitadel_configuration` gains a unit test that
  records this and its search helper reads a missing or null list as no match.
- **Provisions from one policy list.** Two tests under `tests/services/heavy` project one
  `PolicyList` into the three native owners and apply them with the three provisioners; a
  second apply reports the same names as existing or unchanged. The Kubernetes test runs after
  the DolphinDB and OpenMetadata test. Starting the OrbStack cluster restarts the Docker engine
  and stops running containers, so a session fixture in `tests/services/heavy/conftest.py`
  starts the cluster before the session's Docker stacks and stops it after their teardown when
  the Kubernetes test is collected, and leaves an already running cluster as it was.

## Risks / Trade-offs

- The provisions test needs Docker (DolphinDB, OpenMetadata) and the OrbStack Kubernetes
  cluster. It starts the cluster when it is not running and stops it again only when it
  started it, and deletes exactly the namespaces it created.
- The Zitadel stack takes tens of seconds to initialise; the fixture waits for the readiness
  endpoint and the management API.

## Migration Plan

None: test and stack additions only.

## Survey

`tool-survey` listed the installed Skills, the library and the CLIs; none covers a governance
chain acceptance, so the test reuses the repository's service-test helpers, the existing
provisioners and the existing probes' setup as evidence.
