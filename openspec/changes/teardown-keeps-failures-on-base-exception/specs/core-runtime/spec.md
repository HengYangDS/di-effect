## ADDED Requirements

### Requirement: Interrupted Cleanup Keeps Every Failure

When a teardown raises an exception that is not an ordinary error, such as a keyboard interrupt,
scope cleanup MUST still run the remaining teardowns and MUST raise that exception itself, the
last one when several do, even when an ordinary failure was raised after it. Every other exception
the teardowns raised MUST follow it once in its context chain, the interrupts and then the
failures, ending at the exception the caller was handling, which MUST stay as it was.

#### Scenario: an interrupt carries the failures beside it

- GIVEN three teardowns in one scope, the first and the last of which fail with ordinary errors
  and the middle one with an interrupt
- WHEN the scope is cleaned up
- THEN all three teardowns MUST run
- AND cleanup MUST raise the interrupt, although the first teardown, which runs last, failed after
  it
- AND the interrupt's context MUST hold both failures
- AND a second cleanup of the same scope MUST raise nothing
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_an_interrupting_teardown_keeps_the_failures_of_the_others

#### Scenario: a second interrupt keeps the first

- GIVEN three teardowns in one scope, the first of which fails with an ordinary error and the
  other two with interrupts
- WHEN the scope is cleaned up
- THEN cleanup MUST raise the interrupt raised last
- AND its context MUST hold the other interrupt, whose context holds the failure
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_the_failures_join_the_end_of_an_interrupt_chain

#### Scenario: the caller's exception ends the chain unchanged

- GIVEN four teardowns in one scope, two of which fail with ordinary errors and two with
  interrupts
- WHEN the scope is cleaned up while the caller handles an error
- THEN cleanup MUST raise the interrupt raised last
- AND its context chain MUST hold the other interrupt, then both failures as one group, then the
  caller's error
- AND the caller's error MUST keep the context it had
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_cleanup_leaves_the_pending_exception_untouched

#### Scenario: each exception keeps its own context

- GIVEN two teardowns in one scope, each of which raises an interrupt while handling an error of
  its own
- WHEN the scope is cleaned up while the caller handles an error
- THEN the context chain MUST run from the interrupt raised last through its own error, then the
  other interrupt and its own error, to the caller's error
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_each_exception_keeps_the_context_it_was_raised_with

#### Scenario: an exception raised twice joins the chain once

- GIVEN four teardowns in one scope that raise three interrupts, one of them raised by two
  teardowns
- WHEN the scope is cleaned up
- THEN the context chain MUST hold each of the three interrupts once and MUST end
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_an_exception_raised_by_two_teardowns_joins_the_chain_once

#### Scenario: a teardown that raises the caller's exception adds nothing

- GIVEN two teardowns in one scope, one of which raises the very error the caller is handling and
  the other an interrupt
- WHEN the scope is cleaned up while the caller handles that error
- THEN cleanup MUST raise the interrupt, whose context is the caller's error
- AND the caller's error MUST appear once in the chain and keep the context it had
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_a_teardown_that_raises_the_pending_exception_adds_nothing
