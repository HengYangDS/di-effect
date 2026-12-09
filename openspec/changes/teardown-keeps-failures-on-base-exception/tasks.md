# Tasks

## 1. The fix

- [x] 1.1 Make `ScopeTeardown._exit` keep every exception a teardown raises, and `close` raise the
      last `BaseException` itself with the earlier ones and then the failures as its context,
      clearing the record. Verify: the tests of 1.2 pass, and the existing teardown and scope tests
      still pass.
- [x] 1.2 Add `test_an_interrupting_teardown_keeps_the_failures_of_the_others` and
      `test_the_failures_join_the_end_of_an_interrupt_chain`. Verify: both fail on the previous
      `close`, the first fails when `_exit` catches only `Exception`, and the second fails when
      the failures are attached only to an interrupt without a context.

## 2. Gates

- [ ] 2.1 Run the repository's full proof through ETHOS on the final commit and verify that every
      gate passes.
- [x] 2.2 Run `openspec validate teardown-keeps-failures-on-base-exception --strict` and verify that
      it passes.
