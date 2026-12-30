---
subject: di-effect:decision:dolphindb-team-provisioning
role: decision
state: canonical
decision_id: DR-0100
decision_status: accepted
date: 2026-12-30
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0095
---

# DR-0100: The Projected DolphinDB Groups and Grants Are Applied Through the DolphinDB API

## Context

DR-0095 projects a policy list's teams to native owner declarations, including one DolphinDB
group per team with its mapped `TABLE_READ` and `TABLE_WRITE` grants, and calls no native API.
A deployment therefore still created the groups and issued the grants by hand. On 2026-12-30
the owner agreed to the order that applies the declarations through each native owner's API,
with DolphinDB first because a 3.00.6 container runs on this host. The grant API was measured
on 2026-12-30 against DolphinDB 3.00.6 in a fresh container with the Python client 3.0.6.2
(`build/evidence/dolphindb-team-provisioning/probe_results.json` and `probe2_results.json`):
`getGroupList()` returns the group names as an ndarray; `createGroup("di-team-quant")` creates
a group and a second call fails with "The group [di-team-quant] has been existed.";
`grant(group, TABLE_READ, "dfs://prov/pt")` and `TABLE_WRITE` succeed, repeating the same
grant succeeds, and the same holds for `revoke`; a grant on a missing group fails with
"User/Group [...] does not exist." and on a missing table with "The table [...] does not
exist. RefId:S04001".

## Decision

**The kit ships `di_effect_governance.policy.dolphindb_provisioning.apply_dolphindb_groups`, which
converges a DolphinDB server to the projected team groups through a caller-supplied script
runner.**

- **The module is named after its owner.** A second `native_*` module beside `native_owners` would form an undeclared prefix family, which the repository's prefix-family check refuses; `dolphindb_provisioning` names the owner it applies to.
- **A one-method runner, no client dependency.** `ScriptRunner` is a protocol with
  `run(script) -> object`. The caller passes a connected DolphinDB session; the
  governance package imports no DolphinDB client and adds no extra. The runner is trusted to be
  connected as an administrator.
- **Create missing groups, then re-issue every grant.** The call reads `getGroupList()` once,
  calls `createGroup` only for a group whose name is not in that list, and then calls `grant`
  for every mapped privilege of every group. DolphinDB grants are idempotent, so re-issuing is
  the verify-and-converge step: a second run creates nothing and grants the same set.
- **Safe literals only, checked before any script runs.** Names and resources are interpolated
  into script text, so each group name and resource MUST match `^[A-Za-z0-9_.:/\-]+$` and each
  privilege MUST be `TABLE_READ` or `TABLE_WRITE`; anything else is refused with `ValueError`
  before the first call, so a refused declaration changes nothing. The resource is the rule's
  `resource` unchanged: a deployment's policy list names the DolphinDB table path.
- **The result names what happened.** `DolphinDBProvisioning` carries the created group names,
  the groups that already existed, the grants issued and the unmapped rule actions of the
  groups.
- **Runner errors propagate.** A missing table or a refused login stops the call; the steps
  already applied stay applied, and a re-run continues from the current state.

## Alternatives Rejected

- **A DolphinDB client inside the kit.** It would add a dependency, credential handling and a
  connection lifecycle to the governance package; the caller already holds the session.
- **A read-back of grants after issuing them.** DolphinDB 3.00.6 has no `getGrants`,
  `getGroupGrants` or `getAllGrants` token (measured on 2026-12-30), so the grant call's own
  success is the confirmation.
- **Creating every group unconditionally.** `createGroup` fails on an existing group, so a
  re-run would stop at the first group; the group list read avoids it.
- **Revoking grants or deleting groups no longer declared.** Reconciliation of removed
  declarations needs a policy of removal and an audit trail; it stays out of this change.

## Consequences and Boundary

DR-0095 is updated in part: `relations.updated_by` lists DR-0100, and its closing passage
carries "(Added to by DR-0100.)". The Change `dolphindb-team-provisioning` adds the module,
its tests, the data-platform requirement and the guide text. Out of scope and unproved:
removing grants or groups; Kubernetes namespaces and OpenMetadata teams through their APIs;
user and group membership; a DolphinDB connection or CLI of the kit; live behaviour beyond
the probe.

## Evidence and Revisit

Read on 2026-12-30 from the unit tests in
`tests/unit/di_effect_governance/test_native_provisioning.py`: a missing group is created and
an existing one is skipped, every mapped grant is issued on each run, unmapped actions are
reported in the result, and an unsafe name, resource or privilege raises `ValueError` with the
runner called no time. A live probe on 2026-12-30 ran `apply_dolphindb_groups` through a
real DolphinDB 3.00.6 session in a fresh container
(`build/evidence/dolphindb-team-provisioning/probe_apply.py` and
`probe_apply_results.json`): the first run created `di-team-alpha-team` and `di-team-beta` and
issued three grants, the second run created nothing and re-issued the same three, a member of
the read-only group read the table and was refused a write, and a member of the read and write
group read and appended. The container was removed after the run.

Revisit when a deployment revokes grants or removes groups no longer declared; when
Kubernetes or OpenMetadata application enters; when a DolphinDB grant read-back API exists; or
when the policy list names a resource outside the safe literal set.
