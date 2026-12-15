# core-runtime Specification

## Purpose

Runtime behaviour of the `di-effect-core` container that its consumers rely on: registry versions
and the scopes that hold them, disposal of scoped resources, the optional validation and
persistent-map backends.

## Requirements

### Requirement: Registry Versions Stay Valid For The Scopes That Hold Them

The registry MUST publish each change as an immutable version of registrations and aliases and MUST
retain the current and previous versions by default, within configurable positive generation and age
bounds. A scope MUST resolve through the exact version it bound until it is explicitly reset or
released; pruning MUST NOT invalidate a version that an active scope holds. Sync, thread-safe and
async injectors MUST resolve through that binding.

#### Scenario: bounded generations preserve an active old reader

- GIVEN 100 registry generations and an old scope bound before replacement
- WHEN the default retention window prunes unowned old versions
- THEN the old scope MUST still resolve its original registration and aliases
- AND a newly bound scope MUST resolve the current version without mixed cached instances
- Acceptance:
  tests/unit/di_effect_core/test_registry.py::test_registry_versions_keep_default_window_and_release_after_100_generations

#### Scenario: explicit release closes version custody

- GIVEN old scopes and versions have completed their declared use
- WHEN callers explicitly release the scopes and the retired window entries
- THEN at most the current registry version MUST remain retained
- AND a released scope MUST refuse resolution until explicitly reset to an available version
- AND reset and release MUST refuse while the caller has an active request or session scope
- Acceptance:
  tests/unit/di_effect_core/test_scope.py::test_scope_registry_binding_reset_and_explicit_release,
  tests/unit/di_effect_core/test_registry.py::test_registry_released_version_refuses_new_binding_without_mutating_current,
  tests/unit/di_effect_core/test_registry.py::test_registry_versions_keep_default_window_and_release_after_100_generations

#### Scenario: scope cleanup keeps active version custody

- GIVEN a sync, thread-safe or async injector scope bound to an exact registry version
- WHEN the context enters, resolves dependencies, or disposes resources on exit
- THEN the entered context MUST bind its version before yielding to the consumer
- AND reset, shutdown, register and alias MUST refuse before any effect until cleanup completes
- Acceptance:
  tests/unit/di_effect_core/test_scope_asyncio.py::test_public_scope_binds_fresh_nested_context_before_yield,
  tests/unit/di_effect_core/test_scope.py::test_scope_thread_resolution_holds_version_custody,
  tests/unit/di_effect_core/test_scope_asyncio.py::test_real_injector_refuses_active_version_mutation_without_effects,
  tests/unit/di_effect_core/test_scope.py::test_injector_scope_cleanup_keeps_active_version_custody,
  tests/unit/di_effect_core/test_scope_asyncio.py::test_async_injector_scope_cleanup_keeps_active_version_custody

#### Scenario: nested contexts inherit only their own version

- GIVEN nested contexts with explicit user bindings and version-owned dependency caches
- WHEN a child binds its registry version and reads through its ancestors
- THEN explicit bindings and same-version dependency instances MUST remain inheritable
- AND another version's dependency instance MUST NOT cross that context boundary
- Acceptance:
  tests/unit/di_effect_core/test_scope.py::test_same_version_nested_contexts_share_owned_cache_and_user_bindings,
  tests/unit/di_effect_core/test_scope_asyncio.py::test_context_refuses_mixed_versions_and_new_context_isolates_parent_cache

#### Scenario: cancellation and failed disposal stay recoverable

- GIVEN in-flight async resolution, or a singleton whose cleanup fails
- WHEN cancellation unwinds the consumer, or the version that holds the singleton is released
- THEN cancellation MUST release active custody only after unwinding completes
- AND a failed disposal MUST be raised once the release has completed, and the release MUST stand
- AND a later resolution MUST NOT wait on a cancelled creation, nor reuse an old instance after
  reset
- Acceptance:
  tests/unit/di_effect_core/test_scope_asyncio.py::test_cancelled_async_factory_releases_custody_before_native_reset,
  tests/unit/di_effect_core/test_scope_asyncio.py::test_creator_failure_propagates_and_its_cancellation_lets_the_waiter_build,
  tests/unit/di_effect_core/test_scope_asyncio.py::test_failed_shutdown_teardown_is_raised_and_still_releases_the_version,
  tests/unit/di_effect_core/test_scope.py::test_scope_failed_teardown_is_raised_after_the_release_completes

### Requirement: Scope Cleanup Disposes Each Resource Once

Scope cleanup MUST run each declared teardown once, when the scope that holds its instance ends, for
singleton, request and session lifetimes alike; keys that alias one registration share its instance
and its one teardown. A failed teardown MUST NOT stop the remaining teardowns; cleanup MUST then
raise the failure itself when one failed, and one exception group that carries every failure when
several did.

#### Scenario: a shared instance is disposed once

- GIVEN one resource instance reached under a key and its alias, and a second instance under a third
  key
- WHEN the scope that holds them is cleaned up
- THEN each of the two instances MUST be disposed exactly once
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_an_instance_reached_through_an_alias_is_disposed_once

#### Scenario: one failure does not stop the others

- GIVEN two resource instances in one scope, and the one closed first fails to close
- WHEN the scope is cleaned up
- THEN the other instance MUST still be disposed
- AND cleanup MUST raise that failure itself
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_a_failing_teardown_does_not_stop_the_others,
  tests/unit/di_effect_core/test_scope.py::test_scope_runs_each_declared_teardown_once

#### Scenario: several failures are raised together

- GIVEN two resource instances in one scope, both of which fail to close
- WHEN the scope is cleaned up
- THEN both instances MUST be disposed
- AND cleanup MUST raise one exception group that carries both failures
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_several_failing_teardowns_are_raised_as_one_group,
  tests/unit/di_effect_core/test_scope_teardown.py::test_several_failures_are_raised_as_one_exception_group

### Requirement: Model Validation Uses The Current Pydantic Interface

Optional model validation MUST validate through the model class's `model_validate` interface. A
model class that offers only the removed `parse_obj` interface MUST be refused with an error that
names the missing interface, and MUST NOT be validated through it.

#### Scenario: a current model validates

- GIVEN a model class that defines `model_validate`
- WHEN a validator is resolved for it and applied to a mapping
- THEN the mapping MUST be validated through `model_validate`
- Acceptance:
  tests/unit/di_effect_core/test_optional_pydantic.py::test_resolve_model_validator_prefers_model_validate

#### Scenario: a parse_obj-only model is refused

- GIVEN a model class that defines `parse_obj` but not `model_validate`
- WHEN a validator is resolved for it
- THEN resolution MUST fail with an error naming `model_validate`
- Acceptance:
  tests/unit/di_effect_core/test_optional_pydantic.py::test_resolve_model_validator_rejects_parse_obj_only_model

### Requirement: Map Backend Selection Fails Visibly

Selecting a persistent-map backend by name MUST use that backend, or raise an import error that
names it when it is not installed. Automatic selection MUST use the preferred backend when it is
installed and the alternate otherwise. A mode other than automatic or a supported backend name MUST
be refused.

#### Scenario: an explicitly selected backend is missing

- GIVEN the preferred persistent-map backend is not installed
- WHEN that backend is selected by name
- THEN selection MUST raise an import error naming the backend
- AND it MUST NOT fall back to the alternate
- Acceptance:
  tests/unit/di_effect_core/test_map_backend.py::test_map_backend_explicit_immutables_missing_raises

#### Scenario: automatic selection falls back

- GIVEN the preferred persistent-map backend is not installed and the alternate is
- WHEN automatic selection runs
- THEN the alternate backend MUST be selected and reported as selected
- Acceptance:
  tests/unit/di_effect_core/test_map_backend.py::test_map_backend_auto_falls_back_when_immutables_missing

#### Scenario: an unknown mode is refused

- GIVEN a mode that is neither automatic nor a supported backend name
- WHEN a backend is selected
- THEN selection MUST fail with an error listing the supported modes
- Acceptance: tests/unit/di_effect_core/test_map_backend.py::test_map_backend_invalid_mode_raises

### Requirement: Dependency Annotations Resolve As Python Evaluates Them

The container MUST read an injected callable's annotations as Python's own type-hint evaluation
does: a quoted or postponed annotation that names a reachable type resolves to that type, and a
class's annotations include those of its bases. A name that only a type checker can resolve MUST
leave its parameter unmarked and MUST NOT stop registration or resolution.

#### Scenario: a quoted or postponed dependency hint is injected

- GIVEN a class whose constructor names its dependency in a quoted annotation, or in a module that
  postpones annotations
- WHEN the container registers both classes and resolves the first
- THEN the constructor MUST receive an instance of the dependency
- Acceptance:
  tests/unit/di_effect_core/test_injector_annotations.py::test_a_quoted_dependency_hint_is_injected,
  tests/unit/di_effect_core/test_injector_annotations.py::test_a_postponed_dependency_hint_is_injected

#### Scenario: a lazy forward reference breaks a cycle

- GIVEN two classes that depend on each other, one through a lazy marker that names the other in a
  string
- WHEN the container registers both and resolves the first
- THEN it MUST return an instance whose lazy dependency yields the second class
- Acceptance:
  tests/unit/di_effect_core/test_injector_annotations.py::test_a_lazy_string_forward_ref_breaks_a_cycle

#### Scenario: a configuration class reads its bases' fields

- GIVEN a configuration class whose base declares an annotated field
- WHEN it is built from a mapping that sets the field
- THEN the field MUST take the mapping's value and its dictionary form MUST include it
- Acceptance:
  tests/unit/di_effect_stdlib/test_system_config.py::test_base_config_reads_the_fields_of_its_bases

#### Scenario: a name known only to type checkers does not stop resolution

- GIVEN a constructor with one injected dependency and two parameters with defaults, annotated by a
  name imported only for type checking, one alone and one inside an injection marker
- WHEN the container registers and resolves it
- THEN registration and resolution MUST succeed, the dependency MUST be injected and both parameters
  MUST keep their defaults
- Acceptance:
  tests/unit/di_effect_core/test_injector_annotations.py::test_a_name_imported_only_for_type_checking_does_not_stop_resolution

### Requirement: Interrupted Cleanup Keeps Every Failure

When a teardown raises an exception that is not an ordinary error, such as a keyboard interrupt,
scope cleanup MUST still run the remaining teardowns and MUST raise that exception itself, the last
one when several do, even when an ordinary failure was raised after it. Every other exception the
teardowns raised MUST follow it once in its context chain, the interrupts and then the failures,
ending at the exception the caller was handling, which MUST stay as it was.

#### Scenario: an interrupt carries the failures beside it

- GIVEN three teardowns in one scope, the first and the last of which fail with ordinary errors and
  the middle one with an interrupt
- WHEN the scope is cleaned up
- THEN all three teardowns MUST run
- AND cleanup MUST raise the interrupt, although the first teardown, which runs last, failed after
  it
- AND the interrupt's context MUST hold both failures
- AND a second cleanup of the same scope MUST raise nothing
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_an_interrupting_teardown_keeps_the_failures_of_the_others

#### Scenario: a second interrupt keeps the first

- GIVEN three teardowns in one scope, the first of which fails with an ordinary error and the other
  two with interrupts
- WHEN the scope is cleaned up
- THEN cleanup MUST raise the interrupt raised last
- AND its context MUST hold the other interrupt, whose context holds the failure
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_the_failures_join_the_end_of_an_interrupt_chain

#### Scenario: the caller's exception ends the chain unchanged

- GIVEN four teardowns in one scope, two of which fail with ordinary errors and two with interrupts
- WHEN the scope is cleaned up while the caller handles an error
- THEN cleanup MUST raise the interrupt raised last
- AND its context chain MUST hold the other interrupt, then both failures as one group, then the
  caller's error
- AND the caller's error MUST keep the context it had
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_cleanup_leaves_the_pending_exception_untouched

#### Scenario: each exception keeps its own context

- GIVEN two teardowns in one scope, each of which raises an interrupt while handling an error of its
  own
- WHEN the scope is cleaned up while the caller handles an error
- THEN the context chain MUST run from the interrupt raised last through its own error, then the
  other interrupt and its own error, to the caller's error
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_each_exception_keeps_the_context_it_was_raised_with

#### Scenario: an exception raised twice joins the chain once

- GIVEN four teardowns in one scope that raise three interrupts, one of them raised by two teardowns
- WHEN the scope is cleaned up
- THEN the context chain MUST hold each of the three interrupts once and MUST end
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_an_exception_raised_by_two_teardowns_joins_the_chain_once

#### Scenario: a teardown that raises the caller's exception adds nothing

- GIVEN two teardowns in one scope, one of which raises the very error the caller is handling and
  the other an interrupt
- WHEN the scope is cleaned up while the caller handles that error
- THEN cleanup MUST raise the interrupt, whose context is the caller's error
- AND the caller's error MUST appear once in the chain and keep the context it had
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_a_teardown_that_raises_the_pending_exception_adds_nothing

### Requirement: A Version Transition Closes Retired Scopes As One Cleanup

A version transition that retires one or more scopes MUST close every one of them, and MUST report
what they raised exactly as one scope reports its teardowns' failures: the last exception that is
not an ordinary error leaves as itself, every other exception follows it once in its context chain,
and the exception the caller was handling ends that chain unchanged.

#### Scenario: a transition keeps the failure of each scope it retires

- GIVEN a version transition that retires two scopes, each of whose teardown fails, the newer scope
  with an ordinary error and the older one with an interrupt
- WHEN the transition ends without an exception of its own
- THEN both scopes MUST be cleaned up, the newer one first
- AND the transition MUST raise the interrupt, with the ordinary error in its context
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_a_transition_keeps_the_failure_of_each_scope_it_retires

#### Scenario: a transition ends its failures at the caller's exception

- GIVEN a version transition that retires two scopes, each failing with an ordinary error
- WHEN its body raises, so the caller handles an error
- THEN the transition MUST raise one exception group that carries both failures
- AND the caller's error MUST follow that group and keep the context it had
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_a_transition_keeps_the_failures_of_the_scopes_beside_the_caller_exception

#### Scenario: a transition raises the interrupt of the scope it retires last

- GIVEN a version transition that retires two scopes, the older one failing with an ordinary error
  and the newer one with an interrupt
- WHEN the transition ends
- THEN the transition MUST raise the interrupt, with the ordinary error in its context
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_a_transition_raises_an_interrupt_of_the_newest_scope_it_retires

#### Scenario: a transition's interrupt chain ends at the caller's exception

- GIVEN a version transition that retires two scopes, the older one's teardown raising an interrupt
  and the newer one's an ordinary error
- WHEN its body raises, so the caller handles an error
- THEN the chain MUST run from the interrupt through the ordinary error to the caller's error
- AND the caller's error MUST keep the context it had
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_a_transition_ends_its_interrupt_chain_at_the_callers_exception

#### Scenario: a retired teardown that raises the caller's exception adds nothing

- GIVEN a version transition that retires two scopes, the older one's teardown raising the very
  error the caller is handling and the newer one's an ordinary error
- WHEN its body raises that error, so the caller handles it
- THEN the transition MUST raise the newer error, whose context is the caller's error
- AND the caller's error MUST appear once in the chain and keep the context it had
- Acceptance:
  tests/unit/di_effect_core/test_scope_teardown.py::test_a_transition_drops_a_retired_teardowns_raise_of_the_callers_exception
