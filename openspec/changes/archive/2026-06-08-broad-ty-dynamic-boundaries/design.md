# Design: Broad Ty Dynamic Boundary Repair

---

## Boundary

The change stays inside validation helpers for two JSON-like runtime payloads. It does not alter
payload construction, schema keys, promotion decisions, or terminal architecture rows.

## Approach

- Use local `Mapping[str, object]` annotations or casts immediately after `isinstance(..., Mapping)`
  checks where the payload boundary has already validated mapping shape.
- Keep missing mapping checks separate from empty mapping checks so existing validation issues
  remain observable.
- Avoid introducing compatibility wrappers or alias modules.

## Validation

The proof sequence is targeted ty first, then OpenSpec gates, archive, scoped policy, range policy,
local closeout, and final broad policy.
