# Design: docos-planning-semantic-organization-20260608

## First Principles

Planning is not durable truth by itself. It is a sediment process: rough ideas enter as planning,
useful decisions move to their owning authority, executable procedures move to operations, and
obsolete packets stay searchable as historical evidence.

The design therefore uses the existing DocOS axes:

- Subject: what the document governs.
- Role: what job the document does.
- State: whether it can guide current action.
- Relation: what authority it derives from or replaces.

No new planning entity is introduced. Physical movement follows the owning domain:

| Current role                              | Owning domain                 |
| ----------------------------------------- | ----------------------------- |
| recoverable execution continuity          | `docs/operations/continuity/` |
| closeout and extraction corpus accounting | `docs/operations/closeout/`   |
| tooling replacement judgment              | `docs/guides/reference/`      |
| historical planning packets               | `docs/planning/archive/`      |

## Registry Shape

The registry remains the SSOT for physical and logical identities. Moved documents receive the
owning-domain identity produced by the registry synchronizer and update:

- `path`
- `domain`
- `status`
- `knowledge_class`
- `authority`
- `source_of_truth`
- `portal`
- relation fields such as `subject`, `canonical_for`, `derived_from`, and `superseded_by`

This keeps catalog and fact-ledger projections derived rather than hand-maintained.

## Reader Experience

`docs/planning/README.md` becomes a transition map:

1. current authority links first,
1. then live operational/reference surfaces,
1. then historical evidence.

Readers should not need to inspect file names or archive paths to decide whether a planning page is
safe to act on.
