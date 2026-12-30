---
subject: di-effect:decision:zitadel-configuration-as-code
role: decision
state: canonical
decision_id: DR-0106
decision_status: accepted
date: 2026-12-31
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0088
---

# DR-0106: Zitadel Configuration Is Applied Idempotently Through the Management and Actions v2 APIs

## Context

DR-0088, DR-0091, DR-0103 and DR-0104 measured the Zitadel provider configuration by hand and
left provider configuration as code to deployment work. On 2026-12-31 a local Zitadel v4.23.2
probe measured the create, repeat and search behaviour
(`build/evidence/zitadel-config-as-code/ticket.out`): creating an Organization
(`/management/v1/orgs`), a project (`/management/v1/projects`), an OIDC app
(`/management/v1/projects/{id}/apps/oidc`) and an Actions v2 target
(`/v2/actions/targets`) each answered `200` the first time and `409` the second time, with
"Organisation's name or id already taken", "Project already exists on organization",
"Application already exists" and "Errors.Target.AlreadyExists". The searches
`/admin/v1/orgs/_search`, `/management/v1/projects/_search` and
`/management/v1/projects/{id}/apps/_search`, each with a `queries` list holding a
`nameQuery` with `TEXT_QUERY_METHOD_EQUALS`, and `/v2/actions/targets/search` with a
`filters` list holding a `targetNameFilter` with `TEXT_FILTER_METHOD_EQUALS`, returned the named
resource with its id. `/v2/actions/executions` answered `200` twice with the same
`setDate`, an idempotent upsert.

## Decision

**The kit applies a Zitadel configuration declaration with
`di_effect_governance.policy.zitadel_configuration.apply_zitadel_configuration`: it searches
each named resource by exact name, creates only what is missing and sets the execution on
every run.**

- **Declaration.** An `httpx.Client`, the Organization names, the project name, a `ZitadelApp`
  (name, redirect URIs, grant types, access token type), a `ZitadelTarget` (name, endpoint,
  timeout, payload type, interrupt on error) and a `ZitadelExecution` (function, target name).
- **Search, then create.** Each Organization, the project, the app under the project and the
  target is looked up by exact name first; a found resource is reported as existing and a
  missing one is created and reported as created. The execution is always set by `PUT` with
  the target id from the found or created target.
- **Validate before any request.** Names are non-empty strings of at most 200 printable
  characters; redirect URIs and the target endpoint are http or https URLs; timeout, payload
  type, access token type and execution function are non-empty strings; the execution target
  equals the declared target's name. Invalid values raise `ValueError`, wrong types raise
  `TypeError`, both before the first request.
- **Answers.** A status other than `200` raises `RuntimeError` naming the step and status; a
  response body of the wrong shape raises `TypeError`. Resources created before a failure stay
  created and a repeat application converges.
- **Result.** A frozen `ZitadelConfiguration` with the created and existing labels
  (`organization:<name>`, `project:<name>`, `app:<name>`, `target:<name>`) in application order
  and the execution's target ids.

## Alternatives Rejected

- **Creating and treating a conflict as success.** The conflict message differs per resource
  and hides other conflicts; searching first reports what exists and yields the ids the
  execution needs.
- **Updating existing resources.** An update path needs field diffs and destructive change
  rules; this record applies a declaration idempotently and leaves updates out.
- **A CLI or YAML file.** The function takes typed declarations and an HTTP client; a caller
  supplies the connection and token, as the other native-owner provisioners do.

## Consequences and Boundary

DR-0088 is updated in part: `relations.updated_by` lists DR-0106, and the passage DR-0106 adds
under Evidence and Revisit carries "(Added to by DR-0106.)" with its link; the rest of DR-0088
stays in force. The Change `zitadel-configuration-as-code` adds the module, its tests, the
data-platform requirement and the guide text. Out of scope and unproved: updating an existing
resource, deleting resources, users and metadata, human login clients, and connection and token
handling.

## Evidence and Revisit

Measured on 2026-12-31 with ghcr.io/zitadel/zitadel:v4.23.2 and pgvector/pgvector:pg17 on one
host. The ignored local evidence directory `build/evidence/zitadel-config-as-code` holds
`probe_config.py`, `run_probe.sh`, `ticket.out` and `ticket.log`; the probe's secret files and
containers were removed after the run. Unit tests run the module over an `httpx` mock transport.

Revisit when a declaration change must update an existing resource, when a resource must be
deleted, or when Zitadel changes the search or create endpoints.
