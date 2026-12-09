# Tasks

## 1. The fix

- [x] 1.1 Make `ScopeTeardown._exit` keep every exception a teardown raises, and `close` raise the
      last `BaseException` itself, with the earlier ones and then the failures following it once
      in its context chain, ending at the exception the caller was handling, which keeps its own
      context; clear the record. Verify: the tests of 1.2 pass, and the existing teardown and
      scope tests still pass.
- [x] 1.2 Add `test_an_interrupting_teardown_keeps_the_failures_of_the_others`,
      `test_the_failures_join_the_end_of_an_interrupt_chain`,
      `test_cleanup_leaves_the_pending_exception_untouched`,
      `test_each_exception_keeps_the_context_it_was_raised_with`,
      `test_an_exception_raised_by_two_teardowns_joins_the_chain_once` and
      `test_a_teardown_that_raises_the_pending_exception_adds_nothing`. Verify: each fails on a
      copy of `close` broken in the clause it binds: `_exit` catching only `Exception`; no chain
      after the raised interrupt; a plain `raise` of the interrupt, or a chain that does not end
      at the caller's exception; the next exception linked to the previous one instead of the end
      of its own chain; no check for an exception already linked; and no filter for the caller's
      exception.
- [x] 1.3 State the rule in DR-0005 as version 2.5 and in the scope model of
      `docs/architecture/lifecycle-and-diagnostics.md`. Verify: both name the interrupt leaving as
      itself and the caller's exception kept as it was.

## 2. Gates

- [x] 2.1 Have a reviewer who has not seen the change review it whole, and answer each finding in
      the code or in `design.md`. Verify: the review's findings are each answered.
- [x] 2.2 Run the repository's full proof through ETHOS on the final commit and verify that every
      gate passes.
- [x] 2.3 Run `openspec validate teardown-keeps-failures-on-base-exception --strict` and verify that
      it passes.
