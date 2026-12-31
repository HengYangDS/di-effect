---
subject: di-effect:decision:governance-chain-e2e
role: decision
state: canonical
decision_id: DR-0109
decision_status: accepted
date: 2026-12-31
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
---

# DR-0109: The Governance Chain Is Accepted End to End on One Host

## Context

DR-0098 through DR-0108 built the governance chain in separate pieces, each measured against a
probe or a stub: the policy list and its native-owner projections (DR-0095), the three team
provisioners (DR-0100 to DR-0102), the Zitadel configuration and claim mapping (DR-0103,
DR-0106), and the gateway service over TLS with multiple workers and an audit store (DR-0098,
DR-0099, DR-0105, DR-0107). The deep retrospective of 2026-12-31 names one end-to-end acceptance
of the chain on one host as the next step, so that the separate measured pieces become one
accepted path.

## Decision

**A Zitadel Compose stack and two service tests accept the chain against the real systems: the
Zitadel configuration, the signature-checked claims webhook, the gateway service over HTTPS
with two workers and the audit store, and the three team provisions from one policy list.**

- **Zitadel stack on loopback.** `tools/governance/docker-compose.zitadel.yml` runs
  `pgvector/pgvector:pg17` and `ghcr.io/zitadel/zitadel:v4.23.2`, both pinned by digest, with
  the external port equal to the published host port so the issuer is
  `http://localhost:<port>`. The first instance writes the administrator personal access token
  into the mounted bootstrap directory, trusts `host.docker.internal` for the claims webhook
  and publishes its HTTP port on `127.0.0.1` only.
- **Identity chain test.** `tests/services/governance/test_governance_chain.py` applies the
  configuration with `apply_zitadel_configuration` (organization, project, OIDC app, Actions v2
  target and the `preaccesstoken` execution), reads the target's signing key, serves the
  claims webhook on every interface with `verify_action_signature` and
  `action_claims_response`, creates a machine user in the organization with the kind metadata
  and obtains its access token. The gateway service runs as a subprocess of the test with
  `--workers 2`, `--tls-cert`, `--tls-key` and `--audit-db`; `/tables` lists only the allowed
  table, `/read` allows the allowed table and refuses the other with 403, a request without a
  token receives 401, and `AuditStore.find` returns the allow and deny rows for the machine
  subject and the organization team.
- **Empty search answer fix.** Zitadel's proto3 JSON omits an empty repeated field, so the
  first search on a fresh instance answers no result list. `apply_zitadel_configuration`'s
  search helper reads a missing or null list as no match, with a unit test. The end-to-end
  acceptance found this gap.
- **Provisions tests.** `tests/services/heavy/test_governance_provisions.py` projects one policy
  list into `dolphindb_group_grants`, `openmetadata_teams` and `kubernetes_namespaces`. One test
  applies the DolphinDB groups and OpenMetadata teams to the real systems and checks the
  created names and grants; the other applies the Kubernetes Namespace manifest, starts the
  OrbStack cluster when it is not running, stops it again only when it started it, and deletes
  exactly the namespace it created. It runs after the Docker-stack test and starts no Docker
  stack, because starting the cluster restarts the Docker engine.

## Alternatives Rejected

- **Keeping the separate probes as the acceptance.** The probes live under `build/evidence`,
  use fixed ports and docker run scripts and do not run as repository checks; one service
  test per side of the chain reuses the repository's fixtures and Compose stacks.
- **A stub issuer for the gateway.** DR-0092 and DR-0108 already cover a stub provider; the
  chain must prove the real Zitadel token and its claims.
- **Running the human authorization-code login in the chain.** DR-0104 has its own probe; the
  machine-user token carries the same claims and the `jti` claim, and the human flow would add
  the login UI to an acceptance that tests the gateway and the audit store.

## Consequences and Boundary

The Change `governance-chain-e2e` adds the stack, the service tests, the search fix and its
unit test, the data-platform requirement, the guide text and the tools and contribution notes. Out of scope and unproved: a human
authorization-code login in the chain, a production Zitadel deployment, running these tests in
CI, and the chain on a host other than this one.

## Evidence and Revisit

The probes of 2026-12-27 to 2026-12-31 measured each part: the Zitadel configuration API
(`build/evidence/zitadel-config-as-code`), the signature-checked claims webhook
(`build/evidence/zitadel-human-login`, `build/evidence/zitadel-webhook-signature`), the gateway
service against a real Zitadel (`build/evidence/gateway-service`) and the three provisions
(`build/evidence/dolphindb-team-provisioning`, `build/evidence/openmetadata-team-provisioning`,
`build/evidence/kubernetes-team-provisioning`). The two service tests in this Change run the
chain as one path.

Revisit when the chain moves to CI, when a second host runs it, or when Zitadel, DolphinDB,
OpenMetadata or Kubernetes changes an API the chain calls.
