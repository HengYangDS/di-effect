## MODIFIED Requirements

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
- Acceptance: tests/unit/di_effect_core/test_registry.py::test_registry_versions_keep_default_window_and_release_after_100_generations

#### Scenario: explicit release closes version custody

- GIVEN old scopes and versions have completed their declared use
- WHEN callers explicitly release the scopes and the retired window entries
- THEN at most the current registry version MUST remain retained
- AND a released scope MUST refuse resolution until explicitly reset to an available version
- AND reset and release MUST refuse while the caller has an active request or session scope
- Acceptance: tests/unit/di_effect_core/test_scope.py::test_scope_registry_binding_reset_and_explicit_release, tests/unit/di_effect_core/test_registry.py::test_registry_released_version_refuses_new_binding_without_mutating_current, tests/unit/di_effect_core/test_registry.py::test_registry_versions_keep_default_window_and_release_after_100_generations

#### Scenario: scope cleanup keeps active version custody

- GIVEN a sync, thread-safe or async injector scope bound to an exact registry version
- WHEN the context enters, resolves dependencies, or disposes resources on exit
- THEN the entered context MUST bind its version before yielding to the consumer
- AND reset, shutdown, register and alias MUST refuse before any effect until cleanup completes
- Acceptance: tests/unit/di_effect_core/test_scope_asyncio.py::test_public_scope_binds_fresh_nested_context_before_yield, tests/unit/di_effect_core/test_scope.py::test_scope_thread_resolution_holds_version_custody, tests/unit/di_effect_core/test_scope_asyncio.py::test_real_injector_refuses_active_version_mutation_without_effects, tests/unit/di_effect_core/test_scope.py::test_injector_scope_cleanup_keeps_active_version_custody, tests/unit/di_effect_core/test_scope_asyncio.py::test_async_injector_scope_cleanup_keeps_active_version_custody

#### Scenario: nested contexts inherit only their own version

- GIVEN nested contexts with explicit user bindings and version-owned dependency caches
- WHEN a child binds its registry version and reads through its ancestors
- THEN explicit bindings and same-version dependency instances MUST remain inheritable
- AND another version's dependency instance MUST NOT cross that context boundary
- Acceptance: tests/unit/di_effect_core/test_scope.py::test_same_version_nested_contexts_share_owned_cache_and_user_bindings, tests/unit/di_effect_core/test_scope_asyncio.py::test_context_refuses_mixed_versions_and_new_context_isolates_parent_cache

#### Scenario: cancellation and failed disposal stay recoverable

- GIVEN in-flight async resolution, or a singleton whose cleanup fails
- WHEN cancellation unwinds the consumer, or the version that holds the singleton is released
- THEN cancellation MUST release active custody only after unwinding completes
- AND a failed disposal MUST be raised once the release has completed, and the release MUST stand
- AND a later resolution MUST NOT wait on a cancelled creation, nor reuse an old instance after
  reset
- Acceptance: tests/unit/di_effect_core/test_scope_asyncio.py::test_cancelled_async_factory_releases_custody_before_native_reset, tests/unit/di_effect_core/test_scope_asyncio.py::test_creator_failure_propagates_and_its_cancellation_lets_the_waiter_build, tests/unit/di_effect_core/test_scope_asyncio.py::test_failed_shutdown_teardown_is_raised_and_still_releases_the_version, tests/unit/di_effect_core/test_scope.py::test_scope_failed_teardown_is_raised_after_the_release_completes

### Requirement: Scope Cleanup Disposes Each Resource Once

Scope cleanup MUST run each declared teardown once, when the scope that holds its instance ends,
for singleton, request and session lifetimes alike; keys that alias one registration share its
instance and its one teardown. A failed teardown MUST NOT stop the remaining teardowns; cleanup
MUST then raise the failure itself when one failed, and one exception group that carries every
failure when several did.

#### Scenario: a shared instance is disposed once

- GIVEN one resource instance reached under a key and its alias, and a second instance under a
  third key
- WHEN the scope that holds them is cleaned up
- THEN each of the two instances MUST be disposed exactly once
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_an_instance_reached_through_an_alias_is_disposed_once

#### Scenario: one failure does not stop the others

- GIVEN two resource instances in one scope, and the one closed first fails to close
- WHEN the scope is cleaned up
- THEN the other instance MUST still be disposed
- AND cleanup MUST raise that failure itself
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_a_failing_teardown_does_not_stop_the_others, tests/unit/di_effect_core/test_scope.py::test_scope_runs_each_declared_teardown_once

#### Scenario: several failures are raised together

- GIVEN two resource instances in one scope, both of which fail to close
- WHEN the scope is cleaned up
- THEN both instances MUST be disposed
- AND cleanup MUST raise one exception group that carries both failures
- Acceptance: tests/unit/di_effect_core/test_scope_teardown.py::test_several_failing_teardowns_are_raised_as_one_group, tests/unit/di_effect_core/test_scope_teardown.py::test_several_failures_are_raised_as_one_exception_group

### Requirement: Model Validation Uses The Current Pydantic Interface

Optional model validation MUST validate through the model class's `model_validate` interface. A
model class that offers only the removed `parse_obj` interface MUST be refused with an error that
names the missing interface, and MUST NOT be validated through it.

#### Scenario: a current model validates

- GIVEN a model class that defines `model_validate`
- WHEN a validator is resolved for it and applied to a mapping
- THEN the mapping MUST be validated through `model_validate`
- Acceptance: tests/unit/di_effect_core/test_optional_pydantic.py::test_resolve_model_validator_prefers_model_validate

#### Scenario: a parse_obj-only model is refused

- GIVEN a model class that defines `parse_obj` but not `model_validate`
- WHEN a validator is resolved for it
- THEN resolution MUST fail with an error naming `model_validate`
- Acceptance: tests/unit/di_effect_core/test_optional_pydantic.py::test_resolve_model_validator_rejects_parse_obj_only_model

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
- Acceptance: tests/unit/di_effect_core/test_map_backend.py::test_map_backend_explicit_immutables_missing_raises

#### Scenario: automatic selection falls back

- GIVEN the preferred persistent-map backend is not installed and the alternate is
- WHEN automatic selection runs
- THEN the alternate backend MUST be selected and reported as selected
- Acceptance: tests/unit/di_effect_core/test_map_backend.py::test_map_backend_auto_falls_back_when_immutables_missing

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
- Acceptance: tests/unit/di_effect_core/test_injector_annotations.py::test_a_quoted_dependency_hint_is_injected, tests/unit/di_effect_core/test_injector_annotations.py::test_a_postponed_dependency_hint_is_injected

#### Scenario: a lazy forward reference breaks a cycle

- GIVEN two classes that depend on each other, one through a lazy marker that names the other in a
  string
- WHEN the container registers both and resolves the first
- THEN it MUST return an instance whose lazy dependency yields the second class
- Acceptance: tests/unit/di_effect_core/test_injector_annotations.py::test_a_lazy_string_forward_ref_breaks_a_cycle

#### Scenario: a configuration class reads its bases' fields

- GIVEN a configuration class whose base declares an annotated field
- WHEN it is built from a mapping that sets the field
- THEN the field MUST take the mapping's value and its dictionary form MUST include it
- Acceptance: tests/unit/di_effect_stdlib/test_system_config.py::test_base_config_reads_the_fields_of_its_bases

#### Scenario: a name known only to type checkers does not stop resolution

- GIVEN a constructor with one injected dependency and two parameters with defaults, annotated by a
  name imported only for type checking, one alone and one inside an injection marker
- WHEN the container registers and resolves it
- THEN registration and resolution MUST succeed, the dependency MUST be injected and both
  parameters MUST keep their defaults
- Acceptance: tests/unit/di_effect_core/test_injector_annotations.py::test_a_name_imported_only_for_type_checking_does_not_stop_resolution

## REMOVED Requirements

### Requirement: Bounded Gathering Preserves Order And Cleanup

- Reason: No bounded gather exists in the product: the injector's private `_gather` has no
  concurrency limit and cancels its siblings at the first failure, while the requirement asks for
  a limit and for every child to finish before the first failure is raised. It entered with
  `tooling-core-runtime-convergence` from another repository's evidence, and no consumer in
  this tree asks for it.
- Migration: None. A consumer that needs bounded concurrency gathers over its own semaphore;
  the injector keeps its own gather.
