# Design: Native Owner Team Grants

## Context

`PolicyList` in `di_effect_governance.policy.declaration` carries one required `team` on every
rule and `compile_grants` projects the same team-scoped grants to the seven native owners in
`NATIVE_OWNERS`. Only the `gateway` owner consumes them: `GatewayService` loads the policy list
payload and `AgentReadGateway` admits per team (DR-0092, DR-0093). The `kubernetes`,
`openmetadata` and `dolphindb` owners have no derivation from the policy list, so the team
objects and their grants exist only as hand transcription in a deployment. DR-0087 records
that a team is a Zitadel Organization and leaves provisioning grants to DolphinDB groups,
OpenMetadata teams and Kubernetes namespaces out of scope; DR-0066 records that the kit
compiles the policy list and does not call the native owners.

## Goals / Non-Goals

- Goals: pure projections from a policy list to the native team declarations a deployment
  applies for the Kubernetes, OpenMetadata and DolphinDB owners; one native name per team per
  owner; tests; a decision record; the spec delta and guide text.
- Non-Goals: calling the native owner APIs; Kubernetes RBAC roles and bindings; OpenMetadata
  roles, policies and users; DolphinDB privileges beyond the measured table-level read and
  write; write grants to storage or the catalog; a runtime decision point.

## Decisions

- **A pure projection, no API calls.** `di_effect_governance.policy.native_owners` derives the
  native declarations from the policy list alone. A deployment reads them and applies them
  through each owner's native interface; the kit keeps no provisioning client. The gateway
  owner is unchanged: its declaration is the policy list payload the gateway service already
  loads.
- **One team slug and one native name per owner.** A team is a free-text string; the native
  owners have naming rules of their own. `team_slug(team)` lowercases the team, turns every
  run of characters outside `a-z0-9` into one `-`, strips leading and trailing `-`, and
  refuses an empty result or one longer than 22 characters: the 8-character prefix and the
  slug stay within the 30-character DolphinDB group name and the 63-character Kubernetes
  Namespace name. The Kubernetes namespace and the OpenMetadata team name are `di-team-<slug>`;
  the DolphinDB group is `di-team-<slug>`. A
  different team that reduces to the same slug is a collision the deployment sees as a
  duplicate name in the declaration list.
- **Kubernetes: one Namespace manifest per team.** `kubernetes_namespaces(policy)` returns
  one manifest per team: `apiVersion` `v1`, `kind` `Namespace`, `metadata.name`
  `di-team-<slug>` and the annotation `di-effect/team: <team>` (a label value allows only
  letters, digits, `-`, `_` and `.`, so the free-text team goes in an annotation). The first
  phase gives each team its own namespace only; RBAC roles and bindings are out of scope.
- **OpenMetadata: one team payload per team.** `openmetadata_teams(policy)` returns the
  create-team payload of one team per team: `name` `di-team-<slug>`, `displayName` the team
  string and `teamType` `Group`. Roles, policies and user memberships are out of scope
  (DR-0051: attributes cross and rules do not).
- **DolphinDB: one group per team with mapped privilege grants.** `dolphindb_group_grants(policy)`
  returns one group per team named `di-team-<slug>` and the team's privilege grants. Only the
  kit actions with a measured DolphinDB privilege map: `read` to `TABLE_READ` and `write` to
  `TABLE_WRITE`; the other actions have no measured native privilege and are listed as unmapped
  rather than guessed. A privilege grant carries the rule's `resource` unchanged as the
  DolphinDB object path, because the policy list names a table and the DolphinDB table path is
  a deployment binding. A probe on DolphinDB 3.00.6 measured that a group name accepts letters,
  digits, hyphens and underscores, must start with a letter and holds at most 30 characters.
- **Teams come from the rules.** The set of teams is the sorted set of `rule.team` over the
  policy list; a policy list with no rules yields no declarations. A declaration never carries
  a row or column filter or a purpose condition: those stay at the gateway edge.

## Risks / Trade-offs

- A native name built from a slug can collide when two teams differ only in case or
  punctuation; the declaration list then holds one name twice and the deployment must refuse
  it.
- The DolphinDB mapping covers only table-level read and write; `discover`, `export`,
  `correct`, `approve`, `waive` and `administer` have no measured DolphinDB privilege and stay
  unmapped until a probe measures them.
- The projections carry no conditions or obligations; a deployment applies them as the
  unconditional part of the rule and must keep the edge as the place where purpose and expiry
  are checked.

## Verification

- Unit tests in `tests/unit/di_effect_governance/test_native_owners.py`: each projection on a
  two-team policy list returns the expected native names and payloads; the slug rules refuse
  an empty or over-long slug; the DolphinDB mapping keeps `read` and `write`, lists the other
  actions as unmapped and keeps the resource; a policy list with no rules yields no
  declarations; a name collision stays visible.
- `openspec validate --all --strict --json`, Ruff, the type check and the governance tests.
