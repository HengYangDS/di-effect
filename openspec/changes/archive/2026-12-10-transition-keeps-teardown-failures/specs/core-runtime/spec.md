## ADDED Requirements

### Requirement: A Version Transition Closes Retired Scopes As One Cleanup

A version transition that retires one or more scopes MUST close every one of them, and MUST
report what they raised exactly as one scope reports its teardowns' failures: the last exception
that is not an ordinary error leaves as itself, every other exception follows it once in its
context chain, and the exception the caller was handling ends that chain unchanged.

#### Scenario: a transition keeps the failure of each scope it retires

- GIVEN a version transition that retires two scopes, each of whose teardown fails, the newer
  scope with an ordinary error and the older one with an interrupt
- WHEN the transition ends without an exception of its own
- THEN both scopes MUST be cleaned up, the newer one first
- AND the transition MUST raise the interrupt, with the ordinary error in its context
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_a_transition_keeps_the_failure_of_each_scope_it_retires

#### Scenario: a transition ends its failures at the caller's exception

- GIVEN a version transition that retires two scopes, each failing with an ordinary error
- WHEN its body raises, so the caller handles an error
- THEN the transition MUST raise one exception group that carries both failures
- AND the caller's error MUST follow that group and keep the context it had
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_a_transition_keeps_the_failures_of_the_scopes_beside_the_caller_exception

#### Scenario: a transition raises the interrupt of the scope it retires last

- GIVEN a version transition that retires two scopes, the older one failing with an ordinary
  error and the newer one with an interrupt
- WHEN the transition ends
- THEN the transition MUST raise the interrupt, with the ordinary error in its context
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_a_transition_raises_an_interrupt_of_the_newest_scope_it_retires

#### Scenario: a transition's interrupt chain ends at the caller's exception

- GIVEN a version transition that retires two scopes, the older one's teardown raising an
  interrupt and the newer one's an ordinary error
- WHEN its body raises, so the caller handles an error
- THEN the chain MUST run from the interrupt through the ordinary error to the caller's error
- AND the caller's error MUST keep the context it had
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_a_transition_ends_its_interrupt_chain_at_the_callers_exception

#### Scenario: a retired teardown that raises the caller's exception adds nothing

- GIVEN a version transition that retires two scopes, the older one's teardown raising the very
  error the caller is handling and the newer one's an ordinary error
- WHEN its body raises that error, so the caller handles it
- THEN the transition MUST raise the newer error, whose context is the caller's error
- AND the caller's error MUST appear once in the chain and keep the context it had
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_a_transition_drops_a_retired_teardowns_raise_of_the_callers_exception
