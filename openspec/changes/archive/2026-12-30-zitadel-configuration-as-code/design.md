# Design: Zitadel Configuration as Code

## Context

The Zitadel provider configuration was measured by hand in DR-0088, DR-0091, DR-0103 and
DR-0104. Measured on 2026-12-31 against local Zitadel v4.23.2
(`build/evidence/zitadel-config-as-code/ticket.out`): creating an Organization
(`POST /management/v1/orgs`), a project (`POST /management/v1/projects`), an OIDC app
(`POST /management/v1/projects/{id}/apps/oidc`) and an Actions v2 target
(`POST /v2/actions/targets`) each return `200` the first time and `409` the second time, with
"Organisation's name or id already taken", "Project already exists on organization",
"Application already exists" and "Errors.Target.AlreadyExists". The searches
`POST /admin/v1/orgs/_search`, `POST /management/v1/projects/_search`,
`POST /management/v1/projects/{id}/apps/_search` (each with a `queries` list holding a
`nameQuery` with `TEXT_QUERY_METHOD_EQUALS`) and `POST /v2/actions/targets/search` (a
`filters` list holding a `targetNameFilter` with `TEXT_FILTER_METHOD_EQUALS`) return the named
resource with its id. `PUT /v2/actions/executions` answered `200` twice with the same `setDate`,
so it is an idempotent upsert.

## Goals / Non-Goals

- Goals: apply the declaration idempotently; validate before any request; tests with a mock
  transport; a decision record; the spec delta and guide text.
- Non-Goals: updating existing resources, deletion, users and metadata, human login clients,
  connection and token handling.

## Decisions

- **One declaration, one call.** `apply_zitadel_configuration(client, *, organizations,
project, app, target, execution)` takes an `httpx.Client` (as the OpenMetadata provisioning
  does) and frozen declarations `ZitadelApp`, `ZitadelTarget` and `ZitadelExecution`.
- **Search, then create when missing.** Each named resource is looked up by exact name first:
  an organization, the project, the app under the project and the target. A found resource is
  reported as existing; a missing one is created and reported as created. The execution is
  always set by `PUT`, which is an upsert; the target id comes from the found or created
  target.
- **Validate before any request.** Every name must be a non-empty string of at most 200
  printable characters without edge spaces; redirect URIs and the target endpoint must be http
  or https URLs; grant types, timeout, payload type, access token type and execution function
  must be non-empty; the execution's target must equal the declared target's name. Invalid
  values raise `ValueError` and wrong types raise `TypeError`, both before the first request.
- **Unexpected answers raise.** A search or create status outside the accepted set raises
  `RuntimeError` naming the step and status, and a response body of the wrong shape raises
  `TypeError`; the resources already created stay.
- **Result.** A frozen `ZitadelConfiguration`: the created and existing resource labels
  (`organization:<name>`, `project:<name>`, `app:<name>`, `target:<name>`) in application order
  and the execution's target ids.

## Survey

`tool-survey "Zitadel configuration as code provisioning through the Zitadel management and
Actions v2 API"` ran on 2026-12-31: no installed Skill, library or CLI provisions Zitadel
configuration; `httpx` is already a governance dependency and the mock transport covers the
tests.

## Risks / Trade-offs

- Existing resources are found by name only and are not updated; a changed declaration needs a
  later update path.
- The admin Organization search uses the instance admin API; the caller's token needs that
  permission.

## Migration Plan

None: a new module and its tests.
