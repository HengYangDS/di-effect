---
subject: di-effect:decision:native-owner-team-grants
role: decision
state: canonical
decision_id: DR-0095
decision_status: accepted
date: 2026-12-28
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0087
  updated_by: [DR-0100, DR-0101, DR-0102]
---

# DR-0095: The Policy List Projects Its Teams to the Native Owners' Team Declarations

## Context

First-phase multi-team isolation reaches the gateway edge: `TokenVerifier` verifies a bearer
token and `GatewayEdge` and `GatewayService` serve reads per team (DR-0091 to DR-0093). The
policy list in Git carries one required team on every rule and `compile_grants` projects the
same team-scoped grants to each native owner in `NATIVE_OWNERS`, but only the gateway owner
consumes them: the gateway service loads the policy list payload. The Kubernetes, OpenMetadata
and DolphinDB owners have no derivation from the policy list; DR-0087 leaves provisioning
grants to DolphinDB groups, OpenMetadata teams and Kubernetes namespaces out of scope, and
DR-0066 records that a deployment compiles the policy list to each native owner's grants while
the kit keeps no provisioning client. On 2026-12-28 the owner continued the multi-team isolation work with the
remaining block, "authorization delivered to the native owners".

## Decision

**The kit ships `di_effect_governance.policy.native_owners`, pure projections from a policy list
to the native team declarations of the Kubernetes, OpenMetadata and DolphinDB owners; the
gateway owner's declaration stays the policy list payload the gateway service already loads.**

- **One team slug and one native name.** `team_slug` lowercases the team, turns each run of
  characters outside `a-z0-9` into one `-`, strips the ends and refuses an empty slug or one
  longer than 22 characters: the 8-character prefix and the slug stay within the 30-character
  DolphinDB group name and the 63-character Kubernetes Namespace name. The native name of a
  team is the prefix `di-team-` and that slug for all three owners. Two teams that reduce to the same slug keep the same native name in
  both declarations, so the collision stays visible to the deployment.
- **Kubernetes: one Namespace manifest per team.** `kubernetes_namespaces` returns one
  manifest per team with `apiVersion` `v1`, `kind` `Namespace`, `metadata.name` equal to the
  native name and the annotation `di-effect/team` carrying the team string (a label value
  allows only letters, digits, `-`, `_` and `.`).
- **OpenMetadata: one create-team payload per team.** `openmetadata_teams` returns the payload
  of the team endpoint with `name` equal to the native name, `displayName` the team string and
  `teamType` `Group`. Roles, policies and user memberships stay with OpenMetadata (DR-0051:
  attributes cross and rules do not).
- **DolphinDB: one group per team with mapped privileges.** `dolphindb_group_grants` returns
  one group per team named after the team, its privilege grants and the rule actions without a
  measured privilege. Only `read` maps to `TABLE_READ` and `write` to `TABLE_WRITE`, the two
  privileges DR-0075 measured on DolphinDB 3.00.6, and the group name, which accepts letters,
  digits, hyphens and underscores, must start with a letter and holds at most 30 characters;
  each privilege keeps the rule's resource
  unchanged as the DolphinDB object path, because the policy list names a table and the DFS path
  is a deployment binding. The other six actions are listed as unmapped and are not guessed.
- **Teams come from the rules, in sorted order.** The projections take the sorted set of
  `rule.team` over the policy list; a policy list with no rules yields no declaration. The
  projections carry no condition, obligation, row filter or column filter; the gateway edge
  stays the place where purpose and expiry are decided.

## Alternatives Rejected

- **Calling the native owner APIs from the kit.** A provisioning client would need
  credentials, a retry policy and a lifecycle for each owner; the kit projects declarations and
  a deployment applies them, as DR-0066 states.
- **Guessing a DolphinDB privilege for the six unmeasured actions.** DR-0075 measured the
  native grant unit as the table and found no purpose-scoped privilege; inventing a mapping for
  `discover`, `export`, `correct`, `approve`, `waive` or `administer` would claim a control the
  engine does not have.
- **Using the team string as the native name unchanged.** Namespace and team names have their
  own syntax, and a free-text team would silently fail in one owner and pass in another.
  One slug rule keeps the three names equal and checkable.
- **Adding Kubernetes RBAC or OpenMetadata roles in the same change.** The team object is the
  first piece a deployment needs; per-subject bindings need a native identity mapping that is
  not built yet.

## Consequences and Boundary

DR-0087 is updated in part: `relations.updated_by` lists DR-0095, and the passage DR-0095 adds
under Evidence and Revisit carries "(Added to by DR-0095.)" with its link; the rest of DR-0087
stays in force. The Change `native-owner-grants` adds the projection module, its tests, the
data-platform requirement and the guide text. Out of scope and unproved: calling the native
owner APIs to apply the declarations; Kubernetes RBAC roles, bindings and service accounts;
OpenMetadata roles, policies and users; a DolphinDB privilege mapping beyond table-level read
and write; row and column filters; the gateway's own team declaration, which stays the policy
list payload.

## Evidence and Revisit

Read on 2026-12-28 from the unit tests in
`tests/unit/di_effect_governance/test_native_owners.py`: each team projects to a Kubernetes
Namespace, an OpenMetadata team and a DolphinDB group with the native name, the DolphinDB group
maps `read` and `write` and lists the other actions as unmapped, a team that cannot form a slug
is refused while a collision stays visible, and a policy list without rules yields no
declaration. A local DolphinDB 3.00.6 probe of `createGroup` on 2026-12-28 measured that a
hyphenated name is accepted, a name of 30 characters is accepted and 31 is refused, and a name
must start with a letter. Facts read: the DR-0075 measurement of DolphinDB table-level read and
write privileges and of group grants, the DR-0087 team model, and the OpenMetadata v2.1 team
API reference page at `docs.open-metadata.org/v2.1.x/api-reference/teams-and-users/teams/create`.

[DR-0100](dr-0100-dolphindb-team-provisioning.md) applies the projected DolphinDB groups
and grants through the DolphinDB API with `apply_dolphindb_groups`. (Added to by DR-0100;
updated by DR-0101, DR-0102.)

[DR-0101](dr-0101-openmetadata-team-provisioning.md) applies the projected OpenMetadata teams
through the OpenMetadata REST API with `apply_openmetadata_teams`. (Added to by DR-0101;
updated by DR-0102.)

[DR-0102](dr-0102-kubernetes-team-provisioning.md) applies the projected Kubernetes Namespace
manifests through kubectl with `apply_kubernetes_namespaces`. (Added to by DR-0102.)

Revisit when a deployment reconciles declarations removed from the policy list; when a
DolphinDB privilege beyond table-level read and write is measured; when Kubernetes RBAC or
OpenMetadata roles enter; or when the native naming rule needs another form.
