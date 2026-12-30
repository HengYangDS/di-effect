# Design: OpenMetadata Team Provisioning

## Context

`di_effect_governance.policy.native_owners.openmetadata_teams(policy)` returns one create-team
payload per team: `{"name": "di-team-<slug>", "displayName": <team>, "teamType": "Group"}`
(DR-0095). It calls no native API. Measured on 2026-12-30 against OpenMetadata 2.1.1 in a
fresh stack from `tools/openmetadata/docker-compose.openmetadata.yml`
(`build/evidence/openmetadata-team-provisioning/probe_teams_results.json`): `PUT /api/v1/teams`
with the payload answers 201 with the team under the `Organization` parent, version 0.1;
repeating the same PUT answers 200 with the same id and version; a PUT whose `displayName`
changed answers 200 with version 0.2; a missing `teamType` defaults to `Group`; the server
accepted a name with a space and answered 201.

## Goals / Non-Goals

- Goals: apply the projected OpenMetadata teams through the REST API idempotently; validate the
  payload before any request; tests; a decision record; the spec delta and guide text.
- Non-Goals: removing teams no longer declared; team hierarchy, roles, policies and user
  memberships; Kubernetes namespaces through their API; a new dependency or connection code.

## Decisions

- **The existing client, no new dependency.** The client that `openmetadata_client(host, token)`
  returns already carries the server's address and the bot token; the function takes it the way
  `register_openmetadata_table` does and adds no extra to the governance package.
- **PUT every payload to `/v1/teams`.** PUT creates a missing team (201) and updates an existing
  one (200) by name, so a re-run converges without a read. A 201 answer is reported as created,
  a 200 answer as existing.
- **Safe payloads only, checked before any request.** The server accepted `"Bad Name"` on
  2.1.1, so the kit enforces the projected form itself: `name` MUST match
  `^di-team-[a-z0-9]+(-[a-z0-9]+)*$`, `displayName` MUST be a non-empty string and `teamType`
  MUST be `Group`. Anything else is refused with `ValueError` before the first request, so a
  refused declaration changes nothing.
- **What the call returns.** A frozen `OpenMetadataProvisioning`: the created team names and
  the existing team names, in input order.
- **Errors raise.** A status of 400 or above raises `RuntimeError` with the server's message,
  as `register_openmetadata_table` does; the teams already applied stay applied and a re-run
  converges.

## Survey

`tool-survey "apply OpenMetadata team declarations via REST API"` ran on 2026-12-30 before this
change: no installed Skill, library entry or CLI applies the kit's projected OpenMetadata team
payloads; an HTTP mock server is not a client, and the `httpx` dependency already exists in the
governance package's `openmetadata` extra.

## Risks / Trade-offs

- Teams no longer declared are not removed; reconciliation is a later change.
- The client is trusted to carry an administrator or bot token able to write teams; the kit
  adds no permission check.
- The payload validation refuses a team name outside the projected native form; a hand-built
  payload is not accepted.

## Migration Plan

None: new module and tests only.
