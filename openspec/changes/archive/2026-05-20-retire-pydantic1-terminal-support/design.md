# Design: Retire Pydantic 1 Terminal Support

---

## Decision

Make Pydantic support a Python 3.12+ terminal concern:

- The `pydantic` dependency descriptor resolves to `pydantic>=2.13.3`.
- `pydantic-any` and `pydantic-v2` transition descriptors are removed.
- Pydantic model validation requires `model_validate`.
- `optional-pydantic1` and `optional-pydantic2` artifacts, lock generation, install routing, and
  hosted proof lanes are replaced by `optional-pydantic{,-profile}` terminal lanes.

This avoids a compatibility wrapper. The removed v1 names are not kept as aliases.

---

## Rationale

The current py312 epoch should not keep a retired Python 3.6-era package split as live authority.
The existing split creates three costs:

- more lock/proof artifacts than the terminal runtime needs;
- CI lanes proving a branch the project no longer wants to support;
- stdlib/runtime helpers that preserve `parse_obj` as an equal path even though current Pydantic 2
  validation is expressed through `model_validate`.

The slimmer design keeps one pydantic runtime shape and leaves old branch facts in the design-prep
resolution ledger rather than copying them into current behavior.

---

## Boundaries

- This change is a destructive terminal cleanup, not a compatibility migration.
- Optional requirement generation uses profile tables only; unprofiled optional extras belong to the
  base pydantic proof lane.
- Design-prep worktree contents are not edited. The live resolution ledger records which retained
  Pydantic 1 facts were superseded.

---

## Proof Strategy

- Unit tests prove Pydantic model resolution rejects `parse_obj`-only models.
- Stdlib config/validation tests prove v2 and runtime-present paths share the v2 validator.
- Requirements generator tests prove no `optional-pydantic1` output is produced.
- CI template tests prove hosted proof lanes reference only Pydantic 2 groups.
- Artifact checks prove generated requirement and CI projections are synchronized.
