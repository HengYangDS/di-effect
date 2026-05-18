# Design: strict-ruff-py36-alignment

---

## Approach

The repair separates mechanical modernization from compatibility-sensitive suggestions.

- `UP032` is py36-safe because f-strings are available in Python 3.6, so these findings can be fixed
  mechanically and verified by tests plus py36 syntax policy.
- `UP021` and `UP022` recommend `subprocess.run(text=...)` and `subprocess.run(capture_output=...)`;
  the tracked py36 compatibility policy already declares those keyword arguments unavailable on
  Python 3.6.
- The strict Ruff profile therefore keeps `UP` enabled while ignoring only the two subprocess
  rewrite rules that conflict with the repository compatibility boundary.

## Alternatives

- Rewriting the proof runner to use `text=` and `capture_output=` was rejected because it would
  violate `.config/tooling/repo/py36_compat.toml`.
- Adding call-site `noqa` comments was rejected because the incompatibility belongs to the strict
  profile, not to one exceptional command runner.
- Removing all `UP` rules from strict Ruff was rejected because safe modernization rules such as
  `UP032` should continue to reduce recurring quality debt.
