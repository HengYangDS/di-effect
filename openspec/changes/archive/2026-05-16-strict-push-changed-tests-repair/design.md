# Design: strict-push-changed-tests-repair

---

## Approach

Use `command_exit_code` and `command_stdout` for the timed git probe result. In the casting test,
wrap the fake dateutil parser assertion in `try/finally` so the module-level parser cache is cleared
even if the assertion fails.

## Alternatives

- Adding allowlists for direct timed-result access was rejected because the canonical accessor
  boundary already supports the needed result object.
- Removing the parser cache was rejected because the test only needs stronger cleanup.
