# Design: Changed Tests Unique Basetemp

---

## Context

`di-effect test run` already centralizes pytest basetemp behavior. Without an explicit `--basetemp`,
it chooses a run-specific temp root under the test report surface; with an explicit value, it passes
that value through to pytest.

`di-effect test changed` was adding `--basetemp var/tmp/pytest` after building the delegated
`test.run` command. That made every changed-tests invocation share one cleanup-sensitive pytest temp
root. Pytest may remove or recreate the configured basetemp as part of startup, which is unsafe when
multiple local proof processes overlap.

## Decision

Remove the changed-tests override and let `test.run` choose the run-specific basetemp. This keeps
basetemp policy in one owner and preserves explicit user-provided `--basetemp` values because
`append_run_tests_args` still projects the CLI option when supplied.

The regression test captures the delegated command from `_run_changed_tests` and asserts that the
runtime no longer appends `--basetemp var/tmp/pytest`.

## Alternatives Rejected

- Use `var/tmp/pytest/<pid>` in changed-tests: rejected because it keeps basetemp ownership split
  between changed-tests and test-run.
- Retry pre-push without a code change: rejected because the shared basetemp contract remains and
  can race again.
- Disable xdist: rejected because the failure is shared temp-root ownership, not worker count.
