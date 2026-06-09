# Design: strict-push-policy-repair

---

## Approach

The repair keeps strict push policy intact and updates the governed source surfaces that the failing
proof lanes identified.

- Dependency drift is fixed at the contract layer because `di-effect-data` already declares and
  imports `di-effect-contracts`.
- Module drift is fixed by extending the existing task-branch module scope to own the concrete
  preservation and extraction corpus helper modules, then declaring the coordination-status dependency on
  that scope.
- Text-boundary drift is fixed at call sites by replacing direct `json`, `Path.read_text`,
  `Path.open`, and `bytes.decode(..., errors="replace")` usage with existing canonical helpers.
- Test fixture JSON reads/writes use `tests._json` helpers so proof policy and test intent stay
  aligned.

## Alternatives

- Removing the `di-effect-contracts` dependency from `di-effect-data` was rejected because package
  metadata and imports already rely on it.
- Allowlisting individual text-boundary violations was rejected because the affected code can use
  existing helpers without changing behavior.
