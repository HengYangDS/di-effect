# Design: DolphinDB Team Provisioning

## Context

`di_effect_governance.policy.native_owners.dolphindb_group_grants(policy)` returns one
`DolphinDBGroup` per team: the native name `di-team-<slug>`, the mapped privilege grants
(`read` to `TABLE_READ`, `write` to `TABLE_WRITE`, on the rule's resource) and the unmapped
rule actions (DR-0095). It calls no native API. Measured on 2026-12-30 against DolphinDB 3.00.6
in a fresh container (`build/evidence/dolphindb-team-provisioning/probe_results.json`):
`createGroup("di-team-quant")` creates a group and a second call fails with "The group [...]
has been existed."; `getGroupList()` returns the group names as an ndarray; `grant(group,
TABLE_READ, "dfs://prov/pt")` and `TABLE_WRITE` succeed and repeating the same grant succeeds;
`revoke` succeeds and repeating it succeeds; a grant on a missing group fails with "User/Group
[...] does not exist." and on a missing table with "The table [...] does not exist.".

## Goals / Non-Goals

- Goals: apply the projected DolphinDB groups and grants through the DolphinDB API idempotently;
  pure script building with safe quoting; a narrow runner protocol; tests; a decision record;
  the spec delta and guide text.
- Non-Goals: removing grants or groups no longer declared; Kubernetes and OpenMetadata
  application; user membership; a DolphinDB connection or CLI in the kit; measuring live
  behaviour beyond the probe.

## Decisions

- **A runner protocol, not a dependency.** `ScriptRunner` is a one-method protocol
  (`run(script) -> object`). The caller passes a connected DolphinDB session; the
  governance package imports no DolphinDB client and gains no extra.
- **Create missing groups first, then re-issue every grant.** `apply_dolphindb_groups(run,
groups)` reads `getGroupList()` once, calls `createGroup` only for a group whose name is not
  in that list, then calls `grant` for every privilege grant of every group. Grants are
  idempotent on the server, so re-issuing is the verify-and-converge step; a re-run creates
  nothing and grants the same set.
- **Safe literals only.** Names, resources and privileges are interpolated into script text,
  so a name or resource MUST match `^[A-Za-z0-9_.:/\-]+$` and a privilege MUST be one of
  `TABLE_READ` or `TABLE_WRITE`; anything else is refused with `ValueError` before any script
  runs. The group list and the grants are validated before the first call, so a refused
  declaration changes nothing.
- **What the call returns.** A frozen `DolphinDBProvisioning`: the created group names, the
  groups that already existed, the grants issued and the unmapped actions reported; no
  connection state.
- **Errors propagate.** A runner error (a missing table, a refused login) stops the call and
  reaches the caller; the steps already applied stay applied, and a re-run continues from the
  current state because both steps are idempotent.
- **The resource is the rule's resource.** The grant names the rule's `resource` unchanged, so
  a deployment's policy list names the DolphinDB table path (for example `dfs://prov/pt`); the
  kit converts no name.

## Survey

`tool-survey "dolphindb team group grant provisioning for di-effect governance"` ran on
2026-12-30 before this change: no installed Skill, library entry or CLI applies the kit's
projected DolphinDB declarations; the `dolphindb` client is already the repository's DolphinDB
driver and is reached through the runner protocol.

## Risks / Trade-offs

- Grants that the policy list no longer declares are not revoked; reconciliation is a later
  change.
- The runner is trusted to be connected as an administrator; the kit adds no privilege check.
- The quoting rule refuses a resource with a space or quote; such a table name is not accepted.

## Migration Plan

None: new module and tests only.
