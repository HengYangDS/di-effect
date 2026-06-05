# Design: control-plane-session-conflict-alias-removal

---

## Boundary

The old wrapper is removed rather than renamed or re-exported. The canonical callable remains
`describe_shared_checkout_writer_conflict`, because writer leases are the only blocking ownership
authority for checkout mutation.

Session/process functions remain in place where they provide diagnostics:

- `shared_checkout_session_conflicts` still finds visible local sessions for one checkout.
- `describe_shared_checkout_session_diagnostics` still renders process ancestry, active peer, and
  stale-session details.
- `describe_shared_checkout_writer_conflict` still appends those diagnostics when a writer-lease
  conflict exists.

## Guardrail

Residue-boundary gains an exact retired-surface marker for the deleted compatibility callable and
its old wrapper docstring. The marker is intentionally narrow so active session diagnostics can keep
using the word "session" without becoming false positives.

Negative tests may keep the retired callable text as forbidden-surface evidence; active package,
tool, CI, githook, and active document surfaces must fail closed if they reintroduce it.
