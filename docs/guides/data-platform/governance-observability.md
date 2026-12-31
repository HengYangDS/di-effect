---
subject: di-effect:guides:data-platform:governance-observability
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Governance and Observability

This page describes what the product does today for data quality, the data map snapshot, catalog and
lineage payloads, redaction, audit events and telemetry. The code is in `di-effect-data` (`quality`,
`artifacts.snapshots`), `di-effect-governance` and `di-effect-observability`.

The repository owner decided on 2026-11-15
([DR-0051](../../decisions/dr-0051-the-kit-describes-data-and-does-not-enforce-access.md)) that the
kit describes data and does not enforce access, and the access model and the role projection of the
data map left the product. [DR-0066](../../decisions/dr-0066-policy-list-gateway-and-controlled-writer.md)
replaces that point for the data platform: the kit compiles a declarative policy list to each native
owner's grants and owns two minimal enforcement points, the agent read gateway and the controlled
writer boundary. OpenMetadata still decides visibility of the data map; redaction is still a
utility, not access control. See [Policy list, gateway and audit record](#policy-list-gateway-and-audit-record).

[DR-0050](../../decisions/dr-0050-data-platform-companion-services.md) selects the companion
services: OpenMetadata as the data map, OpenLineage as the lineage standard, OpenTelemetry as the
telemetry surface, and the service tests below prove each against a real server. The DataHub
emitter, the OpenMetadata ingestion distribution and the Marquez stack have left.

---

## Data Quality

`di_effect_data.quality` holds the checks. A `DataQualityCheck` has a name, a predicate and a
message; `run_quality_checks(data, checks)` evaluates every check and returns one `ValidationReport`
with an issue for each failed check. It does not stop at the first failure.

| Built-in name | Factory                | Checks                                             |
| ------------- | ---------------------- | -------------------------------------------------- |
| `row_count`   | `check_row_count`      | the row count lies between a minimum and a maximum |
| `schema`      | `check_schema_columns` | the expected columns are present                   |
| `drift_psi`   | `check_drift_psi`      | population stability index against a reference     |
| `drift_ks`    | `check_drift_ks`       | Kolmogorov-Smirnov distance against a reference    |

`resolve_quality_checks(names, params=...)` in `di_effect_data.quality.builtin` turns names into
checks and raises `ValueError` for an unknown name.

`run_great_expectations_checks` in `di_effect_data.quality.engines` runs a list of expectations
through Great Expectations when the extra `di-effect-data[great_expectations]` is installed.

```python
from di_effect_data.quality.builtin import check_row_count
from di_effect_data.quality.definitions import run_quality_checks

report = run_quality_checks([{"order_id": 1}], [check_row_count(min_rows=2)])
assert [issue.key for issue in report.issues] == ["row_count"]
```

The metadata keys `quality.checks`, `quality.severity`, `quality.profile`, `obs.freshness_sla_s`,
`obs.volume.*` and `obs.drift.*` are registered in the [policy registry][registry-policy]. The
registry validates their names and types. No pipeline runner reads `quality.checks` to run checks
for a step: a step calls the functions above itself, as
[`quality_lineage.py`][example-quality-lineage] does.

---

## Data Map Snapshot

`build_data_map_snapshot(specs, ...)` in `di_effect_data.artifacts.snapshots.data_map` builds a
mapping from pipeline specs. It crawls nothing: every fact comes from the specs or from
`dataset_overrides`.

- `datasets`: one entry per dataset name found in the steps' `inputs` and `outputs`, with `id`,
  `owner` (from `catalog.owner`, else `ownership.team`), `tier` (from `catalog.tier`), `schema`,
  `inputs`, `outputs`, and `classification` and `region` when the metadata has
  `governance.classification` and `governance.region`.
- `lineage`: one edge per input and output pair of a step, with the pipeline and step names.
- `snapshot_time`, and `release_version` when one is known.

The same module has `index_data_map_snapshot`, `filter_data_map_snapshot` (by owner, tier, region,
classification or text), `diff_data_map_snapshots`, `compute_data_map_impact` (every dataset
downstream of one) and `compute_data_map_upstream`.

```python
from di_effect_core.markers.injection import Param
from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from di_effect_data.artifacts.snapshots.data_map import compute_data_map_impact
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step

Rows = list[dict[str, object]]


@step(outputs=("ds://demo/raw",))
def extract() -> Rows:
    return [{"order_id": 1}]


@step(inputs=("ds://demo/raw",), outputs=("ds://demo/clean",))
def clean(rows: Param[Rows]) -> Rows:
    return rows


spec = (
    pipeline(
        "orders",
        metadata={
            "dataset.id": "ds://demo/clean",
            "release.version": "v1",
            "catalog.owner": "data-platform",
            "catalog.tier": "gold",
        },
    )
    .steps(extract, clean)
    .build()
)
snapshot = build_data_map_snapshot([spec])
assert compute_data_map_impact(snapshot, "ds://demo/raw") == ("ds://demo/clean",)
```

`build_monitoring_snapshot` in `di_effect_data.artifacts.snapshots.monitoring` computes
`data.cdc.lag_s`, `pit.merge.latency_s`, `run.failure_rate` and stream batch figures from values the
caller passes in. It reads no monitoring system.

`export_mermaid(spec)` in `di_effect_data.pipeline.plan.render` returns the step graph of a spec as
Mermaid text.

---

## Catalog Tables

`di_effect_governance.catalog` has three small types: `DataAssetRef` (name, version, owner, tags,
metadata), `CatalogEntry` (an asset with a description, a schema and metadata) and `Catalog`, an
in-memory register with `register`, `get` and `list_entries`.

`di_effect_governance.catalog.openmetadata` registers an entry as an OpenMetadata table over the
server's REST interface:

| Function                           | Result                                                                                      |
| ---------------------------------- | ------------------------------------------------------------------------------------------- |
| `openmetadata_client`              | an `httpx.Client` for a server's `/api` with a bot token; the caller closes it              |
| `build_openmetadata_table_request` | the server's create-table request: name, schema, columns, description, owners, tags, domain |
| `register_openmetadata_table`      | looks the owner up as a user, then as a team, and puts the table                            |
| `openmetadata_table_fqn`           | the fully qualified name of a table from service, database, schema and table                |

The columns come from the entry's typed `schema["fields"]` (`{"name", "type"}` each, types from
`OPENMETADATA_DATA_TYPES`); an entry without typed fields, an unknown type, an unknown tier or an
unknown owner is refused. The asset's tags become classification tags, `metadata["tier"]` becomes a
tier tag (`gold` is `Tier.Tier1`, `silver` `Tier.Tier2`, `bronze` `Tier.Tier3`) and
`metadata["domain"]` the table's domain. The service, database, schema, classifications and domains
must exist on the server; this module creates none of them.

Install it with `di-effect-governance[openmetadata]`, which adds `httpx`. The service tests in
`tests/services/openmetadata` prove a table round trip, a lineage edge and the refusal of a person
without a role against OpenMetadata 2.1.1; `nox -s services -- tests/services/openmetadata` starts
the [OpenMetadata stack][tools-openmetadata], runs them and removes it.

---

## Lineage Events

`di_effect_governance.lineage.openlineage` builds and emits OpenLineage run events whose datasets
name their physical source:

- `openlineage_namespace(scheme, authority)` builds a namespace in OpenLineage's naming form, for
  example `postgres://host:5432`, `dolphindb://host:8848` or `file`.
- `openlineage_dataset(namespace, name, fields=..., column_lineage=..., facets=...)` builds one
  dataset; the namespace is required. `fields` become the `schema` facet, and `column_lineage`, a
  mapping of each output field to the `(namespace, name, field)` of its input fields, the
  `columnLineage` facet.
- `openlineage_run_event(event_type, run_id=..., job_name=..., inputs=..., outputs=..., ...)` builds
  the event as a mapping, with the `jobType` facet (`BATCH`, integration `DI_EFFECT`, `STEP` or
  `PIPELINE`) and, when `parent_run_id`, `parent_job_namespace` and `parent_job_name` are given, the
  `parent` facet. The producer is the package's PyPI URL with its version. An `ir_envelope` is
  attached as the run facet `ir`.
- `emit_openlineage_event(event, client=...)` rebuilds the mapping as the SDK's run event, these
  four facets as the SDK's facet classes, and emits it through an OpenLineage client. Without a
  `client` it creates the SDK's default client, which reads its transport from the environment (for
  example `OPENLINEAGE_URL`). The SDK requires a UUID run id and a known event type.

Install the client with `di-effect-governance[openlineage]`. The OpenMetadata service tests post a
`COMPLETE` event with column lineage to the server's `/api/v1/openlineage/lineage` and read the edge
back. OpenMetadata matches the event's datasets to its tables by name when no namespace mapping is
configured; it creates no pipeline from an event. The event time is written with `Z`, because the
server refuses `+00:00`. A DataHub user points the OpenLineage client at DataHub's own OpenLineage
endpoint instead.

---

## Redaction and Audit Events

Two modules of `di_effect_governance` are involved:

- `policy/redaction.py`: `redact_record` and `redact_records` replace the values of the named keys
  with a mask (default `***`) and return new mappings. `redact_from_metadata` takes the keys from
  the metadata key `governance.redact_keys`.
- `policy/audit.py`: `build_audit_event(action, actor=..., asset=..., ...)` returns a mapping with
  `action`, `actor`, `asset`, `timestamp` and, when given, `run_id`, `ir` and `metadata`. It builds
  the event; it does not store or send it.

---

## Policy list, gateway and audit record

`di_effect_governance.identity.principals` models the four principal kinds of one OIDC identity:
`person`, `workload_run`, `service_account` and `agent`. Every principal carries a non-empty
`team`. An agent carries its `subject` and its `actor` and never takes a person's identity as
its own; the other kinds carry no actor.

`di_effect_governance.identity.claims` maps verified OIDC claims to one `Principal` with its
team. `principal_from_claims` refuses a missing or blank subject or team, an unknown kind and an
invalid agent actor. `ClaimContract` names the claims, and its defaults come from a local Zitadel
probe: `sub`, the team as `urn:zitadel:iam:user:resourceowner:id` (returned when the scope
`urn:zitadel:iam:user:resourceowner` is requested), and the `urn:di-effect:*` kind, actor and
on-behalf-of claims, which need Zitadel Actions or metadata mapping.

`di_effect_governance.identity.zitadel_actions.action_claims_response` is the provider side's
pure mapping. It turns a Zitadel Actions v2 token-function payload into an `append_claims`
response for the contract's kind, actor and on-behalf-of claims: it keeps only user metadata
entries whose keys equal those claim names, base64-decodes each value (Zitadel sends metadata
values base64-encoded to Actions v2), returns the claims in contract order, and refuses a
non-list `user_metadata`, a missing string key, a non-base64 or empty value and a duplicate key.

The Zitadel side, measured by DR-0088: each team is an Organization and a user's Organization is
its team; the team claim comes from the resourceowner scope, not an Action. The kind, actor and
on-behalf-of claims come from user metadata whose keys equal the claim names, copied into the
token by an Actions v2 `rest_call` target with an execution on the `preaccesstoken` and
`preuserinfo` functions. Actions v2 targets and executions are instance-level, a target pointing
at a local address needs the instance HTTP client deny list relaxed, and Actions v1 (an embedded
script on the Complement Token flow) works but is sunset in ZITADEL V5.

A human user logs in through the Zitadel authorization code flow (DR-0104): an authorization
request to the provider's authorization endpoint redirects to the login UI, a session created
through the session API with the user's login name and password is finalized into an
authorization code, and the app exchanges the code for an ID token and an access token. When the
app's access token type is JWT, both tokens are signed by the provider key and carry the same
audience list, including the project id; the access token carries `jti` and the kind claim from
the user's metadata through the Actions v2 webhook, while the ID token has no `jti`. The
gateway verifier therefore requires a non-empty `jti` claim, so an ID token presented as an
access token is refused.

`di_effect_governance.policy.zitadel_configuration.apply_zitadel_configuration` applies the
provider configuration as code (DR-0106): given an HTTP client and declarations of team
Organizations, a project, an OIDC app, an Actions v2 target and its execution, it searches each
named resource by exact name, creates only what is missing, sets the execution on every run and
reports the created and existing resources.

`di_effect_governance.identity.zitadel_actions.verify_action_signature` verifies an Actions v2
webhook call before its payload is mapped. The call must carry the `Zitadel-Signature` header
Zitadel sends (`t=<unix>,v1=<hex>`, as measured by DR-0103): the function recomputes HMAC-SHA256
keyed with the target signing key over the timestamp, a dot and the raw request body, accepts a
matching `v1` part whose timestamp is no more than 300 seconds old by default, and raises
`ActionSignatureError` for a missing, malformed, stale or mismatched header.

Zitadel is the first-phase OIDC provider, run as a separate, unmodified service reached only over
HTTP; DR-0087 records the provider, the Organization-per-team model and the AGPL boundary.
DolphinDB 3.00.6 reaches it through OAuth 2.0 only. A local probe showed that DolphinDB's
client-credentials `oauthLogin` sends no scope and Zitadel refuses the request for the missing
scope, while Zitadel's userinfo endpoint returns `preferred_username` for a scoped token.
`di_effect_governance.identity.dolphindb_oauth_bridge.DolphinDBOAuthBridge` is that thin
bridge: a WSGI app whose `/token` path forwards DolphinDB's form POST with the scope
`openid profile urn:zitadel:iam:user:resourceowner` added when the request has none, and whose
`/userinfo` path forwards the bearer GET to the userinfo endpoint. `profile` is required for
`preferred_username`; without it DolphinDB refuses with `request userName failed`. DolphinDB
points `oauthTokenUri` at the bridge `/token` path and `oauthUserUri` at `/userinfo`. The
bridge only forwards: it makes no authorization decision, logs no request body, refuses other
paths and methods, and returns 502 when the upstream is unreachable. DR-0089 records the
measured requests and scope.

`di_effect_governance.identity.token_verification.TokenVerifier` is the gateway edge's check
before claim mapping. It holds the provider issuer, the API audience, the JWKS keys, the allowed
algorithms (default RS256), an optional clock leeway and a claim contract. `verify(token)` reads
the token header, refuses an algorithm outside the allowed list, selects the signing key by its
`kid` and skips encryption keys, then checks the signature, issuer, audience, expiry and the
required `exp`, `iss`, `aud` and `jti` claims and requires the contract's subject claim to be a
non-empty string; `principal(token)` maps the verified claims with `principal_from_claims`.
Every failure, including a claim set the mapper refuses, raises `TokenVerificationError`, a
`ValueError`. Configure `audience` with the API's project audience: a Zitadel ID token shares
the issuer, keys, `sub`, resourceowner claims and, for a human login, the project audience, so
the required `jti` claim is what keeps an ID token from being accepted as an access token. The verifier loads
PyJWT through the `oidc` extra, fetches no discovery document or key set and makes no
authorization decision; the edge fetches and caches the JWKS. A local Zitadel v4.23.2 probe
measured its JWKS as RSA RS256 keys and its access token header as RS256 with a matching `kid`
(DR-0091).

`GatewayService` takes a worker count through `--workers` (default one; DR-0105). With more than
one worker the service binds the socket once, prints one listening line, forks that many worker
processes sharing the socket and terminates them when the service is interrupted or terminated;
each worker opens its own SQLite connection to the audit store.

The service terminates TLS when `--tls-cert` and `--tls-key` are given (DR-0107): it wraps the
bound listening socket in a standard library TLS server context, names the listening line with
`https`, refuses one path without the other and reports an unreadable certificate or key as one
configuration error line.

The gateway service runs as a container image built from the workspace (DR-0108):
`tools/gateway/Dockerfile` installs the governance package with the `oidc` extra from the
lockfile into the digest-pinned uv image, runs as the non-root user `gateway` and starts the
module entry point; `tools/gateway/docker-compose.gateway.yml` builds it and runs it with a
configuration directory mounted read-only at `/etc/gateway` holding `policy.json`, `cert.pem`
and `key.pem`, the audit database in the named volume `gateway-audit`, the worker count
`DI_EFFECT_IT_GATEWAY_WORKERS` (default two) and the HTTPS port published on loopback only. A
service test in `tests/services/gateway` builds and starts the stack with a self-signed
certificate and a stub provider and requests the published HTTPS port; run it as
`nox -s services -- tests/services/gateway`.

The chain is accepted end to end on one host (DR-0109). `tools/governance/docker-compose.zitadel.yml`
runs Zitadel v4.23.2 with its Postgres database on loopback and writes the administrator
personal access token into the mounted bootstrap directory.
`tests/services/governance/test_governance_chain.py` applies the configuration with
`apply_zitadel_configuration`, serves the claims webhook with `verify_action_signature`, creates
a machine user with the kind metadata, obtains its access token, runs the gateway service over
HTTPS with two workers and an audit database, checks `/tables`, `/read` and a request without a
token, and reads the allow and deny rows back with `AuditStore.find`.
`tests/services/heavy/test_governance_provisions.py` applies the DolphinDB groups and
OpenMetadata teams projected from one policy list in one test and the Kubernetes namespaces in
another, and applies each again; run them as `nox -s services -- tests/services/governance` and
`nox -s services -- tests/services/heavy/test_governance_provisions.py`.

`di_effect_governance.policy.gateway_http.edge.GatewayEdge` is the stdlib WSGI edge that calls the
verifier and the read gateway. A request carries `Authorization: Bearer <token>`; the edge
builds a `TokenVerifier` from its issuer, audience, algorithms, leeway and claim contract with
the provider JWKS and maps the token to a principal. `GET /tables` with the query parameter
`purpose` once and `candidate` repeated returns the visible candidate tables as JSON;
`POST /read` with a JSON object of `table`, `purpose` and optional `read_mode` returns the
admitted read's table, mode, purpose and policy version. A missing or invalid token is 401 with
a `WWW-Authenticate: Bearer` header, an `AccessDeniedError` from the gateway is 403, a bad
query or body is 400, a body over 1 MiB is 413, an unknown path is 404 and a wrong method is
405 with an `Allow` header; the edge logs no token or header. On the first authenticated request and when the cached key set is older than
`ttl` (default 3600 seconds) the edge fetches the issuer's discovery document, requires it to
name the same issuer, and fetches its `jwks_uri` key list; a failed reload keeps the cached
keys in use, no keys at all is 503, and a failed attempt waits `refresh_cooldown` (default 30
seconds) before the next one. When a token's `kid` matches no signing key the verifier
raises `UnknownSigningKeyError`; the edge reloads discovery and JWKS and retries once, at most
once per `refresh_cooldown` (default 30 seconds), and refuses the token if it is still unknown.
The edge makes no authorization decision and executes no query. DR-0092 records the design.

`di_effect_governance.policy.gateway_http.service.GatewayService` serves that edge as a runnable
process on the standard library WSGI server: `python -m
di_effect_governance.policy.gateway_http.service --issuer URL --audience AUD --policy FILE` loads a
JSON policy list file shaped like `PolicyList.to_payload()` (with `--host`, `--port`,
`--leeway`, `--ttl`, `--refresh-cooldown` and `--timeout` optional), binds the edge and prints
one JSON line with the listening URL before serving. `PolicyList.from_payload` and
`PolicyRule.from_payload` read that file and refuse unknown keys. The service built by
`build_service` gives its gateway an `AuditSink` returned as `GatewayService.audit_sink`, so
every served read decision is recorded; with `--audit-db FILE` the sink is an append-only
SQLite `AuditStore` at that file, and without it the sink is an in-memory `AuditLog`. The service adds
no TLS, worker count or request logging; token checks and the read decision stay in
`GatewayEdge` and `AgentReadGateway`. DR-0093 records the design and a live Zitadel v4.23.2
run: a real access token was listed and admitted for an allowed table, denied with 403 for
another, and missing or tampered tokens got 401.

`di_effect_governance.policy.native_owners` projects the policy list's teams to the native
team declarations of the Kubernetes, OpenMetadata and DolphinDB owners. `team_slug` lowercases a
team, turns each run of characters outside `a-z0-9` into one `-`, strips the ends and refuses an
empty slug or one longer than 22 characters; the native name of a team is `di-team-` and that
slug. `kubernetes_namespaces` returns one Namespace manifest per team with the annotation
`di-effect/team`; `openmetadata_teams` returns one create-team payload per team with `teamType`
`Group`; `dolphindb_group_grants` returns one group per team with its privilege grants, mapping
only `read` to `TABLE_READ` and `write` to `TABLE_WRITE` (the privileges DR-0075 measured) and
listing the other actions as unmapped. Teams come from the rules in sorted order, and the
projections call no native API; the gateway owner's declaration stays the policy list payload
the gateway service loads. DR-0095 records the design.

`di_effect_governance.policy.dolphindb_provisioning.apply_dolphindb_groups(session, groups)` applies
those DolphinDB declarations through a script runner: the caller passes a connected DolphinDB
session. It reads `getGroupList()`, creates each missing group once, then re-issues
every mapped `grant`; grants are idempotent on DolphinDB, so a re-run creates nothing and
grants the same set. It returns a `DolphinDBProvisioning` with the created and existing groups,
the grants issued and the unmapped actions. Group names and resources must match
`^[A-Za-z0-9_.:/-]+$` and a privilege must be `TABLE_READ` or `TABLE_WRITE`; anything else is
refused with `ValueError` before any script runs. DR-0100 records the design.

`di_effect_governance.policy.openmetadata_provisioning.apply_openmetadata_teams(client, teams)`
applies the projected OpenMetadata team payloads through the REST API: it PUTs each payload to
`/v1/teams` with a client from `openmetadata_client`, a 201 answer is reported as created and
any other success as existing. A team name must be `di-team-<slug>`, its display name
non-empty and its team type `Group`; anything else is refused with `ValueError` before any
request. DR-0101 records the design.

`di_effect_governance.policy.kubernetes_provisioning.apply_kubernetes_namespaces(kubectl, manifests)`
applies the projected Namespace manifests through a kubectl runner, which runs kubectl's
`apply` with the manifest on standard input and returns its output. kubectl's word for each namespace decides the
result: `created`, `configured` or `unchanged`; any other answer raises `RuntimeError`. A
manifest must be a `v1` `Namespace` named `di-team-<slug>` with a mapping of string
annotations; anything else is refused with `ValueError` before any apply. DR-0102 records the
design.

`di_effect_governance.policy.declaration` holds the Git policy list. A `PolicyRule` has a unique
`rule_id`, a required `team`, a `subject`, one or more `actions` (`discover`, `read`, `write`,
`export`, `correct`, `approve`, `waive`, `administer`), a `resource`, `conditions` (`purpose`,
`environment`, `region`, `classification`, `licence`, `expires_at`) and `obligations`. A `*`
subject means any principal of the rule's team, and there is no wildcard team.
`compile_grants(policy_list)` emits the same grants for every native owner in `NATIVE_OWNERS`
(`catalog`, `storage`, `kubernetes`, `openmetadata`, `orchestrator`, `gateway`, `audit`), and each
`Grant` carries its rule's `team`; there is no runtime general decision point.

`di_effect_governance.policy.gateway` holds the two boundaries:

- `AgentReadGateway(policy_list, at=None)` lists the candidate tables a principal may discover or
  read for a stated purpose, admits a read only when a rule of the principal's own team grants
  the `read` action (a `discover`-only rule does not admit a read) with its read mode (`final`,
  `provisional`, `as_of`, `pinned`, `audit`), and refuses anything else with `AccessDeniedError`.
  A rule naming the same subject in another team neither admits a read nor lists its table. A rule with an
  `expires_at` condition no longer admits once that instant has passed (`at` fixes the instant for
  tests). A direct bucket read is always refused; `refuse_direct_bucket_read(uri)` refuses an
  object-storage or file path. The gateway is the kit's only guard: a caller that reads object
  storage directly bypasses the policy list.
- `ControlledWriter(catalog, prefix, service_account, purpose, policy_version, audit=None)`
  admits a write only from a `service_account` principal naming the writer and only under the
  declared prefix; any other write, a path outside the prefix, or a path with an empty, `.` or
  `..` segment raises `AccessDeniedError` (a `ValueError` for a malformed path). A trailing
  slash on the prefix is dropped. With an `audit` log it records one `AuditEvent` per write
  decision: `allow` with the catalog, target, purpose and policy version of the declaration,
  or `deny` with reason code `not_writer_account` or `outside_prefix`; a failed log write
  refuses the write. DR-0098 records the design.
- `AgentReadGateway(policy_list, at=None, audit=None)` records one `AuditEvent` per read
  decision in the `AuditSink` it is given and records nothing without one. An admitted read is
  `allow` with the principal's subject, team, actor, acting-on-behalf-of and auth method, the
  table, read mode, purpose, policy version and the admitting rule id; a refused read is
  `deny` with reason code `direct_bucket_read` or `access_denied`. The gateway checks the read
  mode, table and purpose first, so a malformed request raises `ValueError` and records
  nothing; a failed log write refuses the read, which the edge answers with 503
  `audit_unavailable`. DR-0097 records the design.

`di_effect_governance.policy.audit` holds the closed `AuditEvent` record: subject, team, actor,
acting-on-behalf-of, authentication method, action, resource type, dataset id, physical binding,
alias and version, run id, pipeline IR hash, code version, parameters digest, input pins
(`PinRef(catalog, snapshot_id)`), output snapshot, read mode, knowledge cutoff, purpose,
environment, region, decision, policy version, matched rule, obligations, result, reason code,
approval id and exception id. It has a fixed field set and no free-form payload, so raw row values
cannot enter it. Its read mode belongs to a read record: a `read` record requires one, and a
record of any other action, such as a write, carries none. `find_audit_records` filters by
subject, team, actor, purpose, policy version, read mode and the whole pin vector. `AuditSink` is the one-method protocol both sinks satisfy.
`AuditLog()` is the in-memory, thread-safe sink that filters through `find_audit_records`.
`di_effect_governance.policy.audit_store.AuditStore(path)` is the durable store: one SQLite
database file with one row and one column per closed-record field, triggers that refuse every
update and delete, `record(event)` and `find` with the same filters, and `OSError` on a failed
write. DR-0099 records the design. The legacy `build_audit_event` payload stays.

The OpenMetadata table request carries attributes (owners, tags, tier and domain) and refuses
policy rule metadata keys such as `rules` or `conditions`.

## Telemetry

`di-effect-observability` has two hook plugins. Both listen to the core hook events
(`di.resolve.start`, `di.resolve.end`, `di.resolve.error`, `di.computation.start`,
`di.computation.end`, and for OpenTelemetry also `di.scope.enter` and `di.scope.exit`). The hook
contract is in [DR-0027](../../decisions/dr-0027-hook-contracts.md).

| Plugin                | Extra     | Emits                                                                                                                                            |
| --------------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `MetricsPlugin`       | `metrics` | Prometheus counters `di_dependency_calls`, `di_computation_calls`; histograms `di_dependency_duration_ms`, `di_computation_duration_ms`          |
| `OpenTelemetryPlugin` | `otel`    | spans for resolution, computation and scope; counters `di.resolve.count`, `di.resolve.slow`, `di.resolve.error`; histogram `di.resolve.duration` |

- Neither plugin starts a server or configures an exporter. The application exposes the Prometheus
  registry and configures the OpenTelemetry exporter
  ([DR-0015](../../decisions/dr-0015-opentelemetry.md)).
- The OpenTelemetry plugin turns on once the API and the SDK import. Each span starts under the
  plugin's newest open span, or under the application's current span, so a resolution inside
  another, and a resolution or computation inside a scope, is its child. The plugin does not change
  the current span, so a span that a factory opens is not a child of the resolution's span. The
  event of a slow dependency is added before its span ends, and an attribute without a value is left
  out. The run identifier bound by `event_context(run_id=...)` reaches every span as `di.run_id`.
- `nox -s services` runs `tests/services/telemetry` against the [Collector stack][tools-collector]:
  the spans and metrics of one run go over OTLP/HTTP to an OpenTelemetry Collector, which writes
  them to a file, and the spans carry the run identifier of the run's OpenLineage event.

---

## Examples

Each example is a module that returns a payload; run it with `python -m <module>` from the
repository root.

| Example                                                 | Shows                                               |
| ------------------------------------------------------- | --------------------------------------------------- |
| [`quality_lineage.py`][example-quality-lineage]         | built-in checks, a data map snapshot, lineage edges |
| [`catalog_governance.py`][example-catalog-governance]   | contracts, a snapshot, catalog and lineage payloads |
| [`compliance.py`][example-compliance]                   | redaction, a cost check and audit events            |
| [`pipeline_monitoring.py`][example-pipeline-monitoring] | a monitoring snapshot                               |
| [`hot_path_health.py`][example-hot-path-health]         | health figures added to a data map snapshot         |

An example writes its files under `build/runtime/work/examples/e2e/`, or under the directory named
in `DI_EFFECT_E2E_ARTIFACTS_DIR`. The example tests are
[`tests/integration/examples/test_examples_smoke.py`][test-smoke] and
[`tests/integration/data_platform/test_data_platform_examples.py`][test-examples].

[example-catalog-governance]: ../../../examples/data_platform/governance/catalog_governance.py
[example-compliance]: ../../../examples/data_platform/governance/compliance.py
[example-hot-path-health]: ../../../examples/data_platform/observability/hot_path_health.py
[example-pipeline-monitoring]: ../../../examples/data_platform/observability/pipeline_monitoring.py
[example-quality-lineage]: ../../../examples/data_platform/governance/quality_lineage.py
[registry-policy]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[test-examples]: ../../../tests/integration/data_platform/test_data_platform_examples.py
[test-smoke]: ../../../tests/integration/examples/test_examples_smoke.py
[tools-collector]: ../../../tools/observability/docker-compose.collector.yml
[tools-openmetadata]: ../../../tools/openmetadata/docker-compose.openmetadata.yml
