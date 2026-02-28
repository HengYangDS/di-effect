# 1. Data Contract and Change Governance

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Prevent silent breakage across producers and consumers.

Key takeaways:

- Contract changes are versioned and audited.
- Compatibility rules are enforced in CI and at run time.

| Aspect     | Policy                  | Metadata keys                            | Notes                                             |
| ---------- | ----------------------- | ---------------------------------------- | ------------------------------------------------- |
| Schema     | version + compatibility | `schema.version`, `schema.compatibility` | backward/forward rules                            |
| Validation | gate on release         | `quality.checks`, `quality.profile`      | fail fast in prod                                 |
| Ownership  | accountable owner       | `catalog.owner`, `ownership.team`        | routed alerts                                     |
| Release    | immutable tags          | `release.version`                        | deterministic rollback; script hash from registry |

Change workflow:

1. Propose new `schema.version` and compatibility.
2. Run shadow validation in test.
3. Promote with `release.version` pinned.
4. Deprecate old version after TTL.

Compatibility rules (minimal):

| Change type   | Allowed | Gate              | Notes                  |
| ------------- | ------- | ----------------- | ---------------------- |
| Add column    | yes     | shadow validation | default value required |
| Remove column | no      | block             | requires new version   |
| Type widen    | yes     | canary            | backward compatible    |
| Type narrow   | no      | block             | breaking change        |

#### Dataset Identity and Rename Policy (Minimal)

Key takeaways:

- Dataset identity is stable; names can change only via aliases.
- Renames are governance events and require lineage and impact updates.

Rules (minimal):

| Case            | Rule                                   | Evidence                       | Notes                       |
| --------------- | -------------------------------------- | ------------------------------ | --------------------------- |
| Rename          | keep stable dataset id; add alias      | impact report + lineage update | dual publish for TTL window |
| Merge/split     | create new dataset ids                 | impact report + migration plan | old ids deprecated          |
| Namespace clash | resolve by namespace, no global rename | catalog owner approval         | avoids hidden collisions    |

Notes:

- Aliases live in the catalog layer, not in pipeline code.
- Renames must update the data map and downstream ownership records.
