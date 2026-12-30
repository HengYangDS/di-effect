---
subject: di-effect:decision:openmetadata-team-provisioning
role: decision
state: canonical
decision_id: DR-0101
decision_status: accepted
date: 2026-12-31
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0095
---

# DR-0101: The Projected OpenMetadata Teams Are Applied Through the OpenMetadata API

## Context

DR-0095 projects a policy list's teams to native owner declarations, including one OpenMetadata
create-team payload per team, and calls no native API. DR-0100 applied the DolphinDB
declarations through a script runner. On 2026-12-30 the owner asked to continue the same work
for OpenMetadata. The team API was measured on 2026-12-30 against OpenMetadata 2.1.1 in a
fresh stack from `tools/openmetadata/docker-compose.openmetadata.yml` with the seeded admin
account (`build/evidence/openmetadata-team-provisioning/probe_teams_results.json`):
a `PUT` to `/api/v1/teams` with `{"name", "displayName", "teamType": "Group"}` answers 201
with the
team under the `Organization` parent and version 0.1; repeating the same PUT answers 200 with
the same id and version; a PUT whose `displayName` changed answers 200 with version 0.2; a
payload without `teamType` defaults to `Group`; the server answered 201 to a name with a space.

## Decision

**The kit ships `di_effect_governance.policy.openmetadata_provisioning.apply_openmetadata_teams`,
which PUTs the projected team payloads to `/v1/teams` through an `httpx.Client`.**

- **The existing client, no new dependency.** The caller passes the client that
  `openmetadata_client(host, token)` returns, as `register_openmetadata_table` does; the
  governance package gains no extra and builds no connection.
- **PUT every payload.** PUT creates a missing team (201) and updates an existing one by name
  (200), so a re-run converges without a read. A 201 answer is reported in `created`, any
  a 200 answer in `existing`, in input order; any other status raises `RuntimeError`.
- **Safe payloads only, checked before any request.** The server accepted a name with a space
  on 2.1.1, so the kit enforces the projected form itself: `name` MUST match
  `^di-team-[a-z0-9]+(?:-[a-z0-9]+)*$` and hold at most the prefix plus `SLUG_MAX_LENGTH`
  characters, `displayName` MUST be a non-empty string and
  `teamType` MUST be `Group`. Anything else is refused with `ValueError` before the first
  request.
- **A refusal raises.** A status of 400 or above raises `RuntimeError` with the server's
  message, as `register_openmetadata_table` does; the teams already applied stay applied and a
  re-run converges.

## Alternatives Rejected

- **Reading the team list first and creating only missing teams.** PUT is an upsert by name
  and a repeated PUT changes nothing (measured), so a read adds a request and a race without a
  benefit.
- **Skipping the payload check.** The server accepted `"Bad Name"`, so a malformed declaration
  would create a team the policy list never named; the kit refuses it instead.
- **Removing teams no longer declared.** Reconciliation of removed declarations needs a policy
  of removal and an audit trail; it stays out of this change.

## Consequences and Boundary

DR-0095 is updated in part: `relations.updated_by` lists DR-0101, and its closing passage
carries the OpenMetadata application with "(Added to by DR-0101.)". The Change
`openmetadata-team-provisioning` adds the module, its tests, the data-platform requirement and
the guide text. Out of scope and unproved: removing teams; team hierarchy, roles, policies and
user memberships; Kubernetes namespaces through their API; a new dependency.

## Evidence and Revisit

Read on 2026-12-31 from the unit tests in
`tests/unit/di_effect_governance/test_openmetadata_provisioning.py`: two projected teams are
created on the first run and reported as existing on the second, an unsafe name, display name
or team type raises `ValueError` with no request sent, and a 400 answer raises `RuntimeError`
with the server's message. A live probe on 2026-12-31 ran `apply_openmetadata_teams` against
an OpenMetadata 2.1.1 stack from the repository's compose file
(`build/evidence/openmetadata-team-provisioning/probe_apply.py` and
`probe_apply_results.json`): the first run created `di-team-quant-team` and `di-team-platform`,
the second reported both as existing, and a third run with a changed display name reported both
as existing and left the team at version 0.2 with the new name. The stack was removed after
the run.

Revisit when a deployment removes teams no longer declared; when Kubernetes namespaces enter;
or when a team payload beyond name, display name and type is needed.
