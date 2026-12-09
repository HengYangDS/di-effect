## ADDED Requirements

### Requirement: Interrupted Cleanup Keeps Every Failure

When a teardown raises an exception that is not an ordinary error, such as a keyboard interrupt,
scope cleanup MUST still run the remaining teardowns and MUST raise that exception itself, the
last one when several do. Every other exception the teardowns raised MUST travel with it as its
context, the earlier interrupts first and then the failures in the form ordinary cleanup raises
them, and nothing MUST remain recorded once cleanup ends.

#### Scenario: an interrupt carries the failures beside it

- GIVEN three teardowns in one scope, the first and the last of which fail with ordinary errors
  and the middle one with an interrupt
- WHEN the scope is cleaned up
- THEN all three teardowns MUST run
- AND cleanup MUST raise the interrupt, whose context holds both failures
- AND a second cleanup of the same scope MUST raise nothing
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_an_interrupting_teardown_keeps_the_failures_of_the_others

#### Scenario: a second interrupt keeps the first

- GIVEN three teardowns in one scope, the first of which fails with an ordinary error and the
  other two with interrupts
- WHEN the scope is cleaned up
- THEN cleanup MUST raise the interrupt raised last
- AND its context MUST hold the other interrupt, whose context holds the failure
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_the_failures_join_the_end_of_an_interrupt_chain
