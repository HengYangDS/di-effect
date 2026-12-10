# Tasks

## 1. The fix

- [x] 1.1 Move the record-to-exception step of `ScopeTeardown.close` into
      `_raise_failures(raised, pending)` in `scope/runtime/teardown.py`, and add
      `close_all(teardowns, pending)`, which closes each scope into one record and raises it by the
      same function. Verify: the existing teardown tests pass unchanged.
- [x] 1.2 Make `ScopeManager.version_transition` close the scopes it retired through `close_all`
      instead of an outer `ExitStack`. Verify: `test_a_transition_keeps_the_failure_of_each_scope_it_retires`
      and `test_a_transition_keeps_the_failures_of_the_scopes_beside_the_caller_exception` pass, and
      each fails on the removed `ExitStack` form.
- [x] 1.3 State the transition rule in DR-0005 as version 2.6 and in the scope model of
      `docs/architecture/lifecycle-and-diagnostics.md`; add the `CHANGELOG.md` entry. Verify: both
      documents name the transition closing its retired scopes by the same rule.
- [x] 1.4 Answer the review: read `sys.exception()` in the `finally` rather than before the
      `yield`, gave `close_all` the body's exception, and added the three tests that falsify the
      read and the filter. Verify: the pre-`yield` read fails
      `test_a_transition_ends_its_interrupt_chain_at_the_callers_exception`, and removing the
      filter in `_raise_failures` fails
      `test_a_transition_drops_a_retired_teardowns_raise_of_the_callers_exception`.

## 2. Gates

- [x] 2.1 Have a reviewer who has not seen the change review it whole, and answer each finding in
      the code or in `design.md`. Verify: the review's findings are each answered in 1.2 and 1.4.
- [x] 2.2 Run the repository's full proof through ETHOS on the final commit and verify that every
      gate passes.
- [x] 2.3 Run `openspec validate transition-keeps-teardown-failures --strict` and verify that it
      passes.
