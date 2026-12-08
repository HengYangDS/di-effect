# core-runtime Specification

## Purpose

Runtime behaviour of the `di-effect-core` container that its consumers rely on: registry versions
and the scopes that hold them, disposal of scoped resources, bounded asynchronous gathering, the
optional validation and persistent-map backends.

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

#### Scenario: explicit release closes version custody

- GIVEN old scopes and versions have completed their declared use
- WHEN callers explicitly release the scopes and the retired window entries
- THEN at most the current registry version MUST remain retained
- AND a released scope MUST refuse resolution until explicitly reset to an available version
- AND reset and release MUST refuse while the caller has an active request or session scope

#### Scenario: scope cleanup keeps active version custody

- GIVEN a sync, thread-safe or async injector scope bound to an exact registry version
- WHEN the context enters, resolves dependencies, or disposes resources on exit
- THEN the entered context MUST bind its version before yielding to the consumer
- AND reset, shutdown, register and alias MUST refuse before any effect until cleanup completes

#### Scenario: nested contexts inherit only their own version

- GIVEN nested contexts with explicit user bindings and version-owned dependency caches
- WHEN a child binds its registry version and reads through its ancestors
- THEN explicit bindings and same-version dependency instances MUST remain inheritable
- AND another version's dependency instance MUST NOT cross that context boundary

#### Scenario: cancellation and failed disposal stay recoverable

- GIVEN in-flight async resolution or a singleton whose cleanup fails
- WHEN cancellation unwinds the consumer or the caller retries the failed disposal
- THEN cancellation MUST release active custody only after unwinding completes
- AND failed disposal MUST retain the existing version and cache until a successful explicit retry
- AND a fresh resolution after reset MUST NOT reuse a cancelled waiter or an old instance

### Requirement: Scope Cleanup Disposes Each Resource Once

Scope cleanup MUST dispose each distinct resource instance once per cleanup attempt, however many
keys resolve to it, for singleton, request and session lifetimes alike. A failed disposal MUST NOT
stop the remaining disposals; cleanup MUST then fail with one error that states how many instances
failed and names them.

#### Scenario: a shared instance is disposed once

- GIVEN one resource instance resolved under two keys and a second instance under a third key
- WHEN the scope that holds them is cleaned up
- THEN each of the two instances MUST be disposed exactly once

#### Scenario: one failure does not stop the others

- GIVEN two resource instances in one scope, the first of which fails to close
- WHEN the scope is cleaned up
- THEN the second instance MUST still be disposed
- AND cleanup MUST raise one error reporting one failed instance

### Requirement: Bounded Gathering Preserves Order And Cleanup

Gathering awaitables under a concurrency limit MUST return results in input order, including every
position of an awaitable passed more than once, and MUST refuse a non-positive limit. A failing
child MUST NOT abandon the others: all run to completion and the first failure is then raised.
Cancelling the call or a child MUST cancel the remaining children and wait for their cleanup before
the cancellation leaves the call.

#### Scenario: a repeated future fills each of its positions

- GIVEN one future passed twice to a bounded gather
- WHEN the future resolves, before or after the call begins
- THEN the result list MUST hold its value at both positions

#### Scenario: a failing child lets the others finish

- GIVEN three awaitables under a limit of two, the second of which raises
- WHEN the bounded gather runs
- THEN all three MUST start and finish
- AND the call MUST then raise the second awaitable's error

#### Scenario: cancellation waits for child cleanup

- GIVEN a bounded gather whose children are suspended with cleanup still to run
- WHEN the call, or one child, is cancelled
- THEN every remaining child MUST be cancelled
- AND the call MUST NOT finish until each child's cleanup has completed

### Requirement: Model Validation Uses The Current Pydantic Interface

Optional model validation MUST validate through the model class's `model_validate` interface. A
model class that offers only the removed `parse_obj` interface MUST be refused with an error that
names the missing interface, and MUST NOT be validated through it.

#### Scenario: a current model validates

- GIVEN a model class that defines `model_validate`
- WHEN a validator is resolved for it and applied to a mapping
- THEN the mapping MUST be validated through `model_validate`

#### Scenario: a parse_obj-only model is refused

- GIVEN a model class that defines `parse_obj` but not `model_validate`
- WHEN a validator is resolved for it
- THEN resolution MUST fail with an error naming `model_validate`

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

#### Scenario: automatic selection falls back

- GIVEN the preferred persistent-map backend is not installed and the alternate is
- WHEN automatic selection runs
- THEN the alternate backend MUST be selected and reported as selected

#### Scenario: an unknown mode is refused

- GIVEN a mode that is neither automatic nor a supported backend name
- WHEN a backend is selected
- THEN selection MUST fail with an error listing the supported modes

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

#### Scenario: a lazy forward reference breaks a cycle

- GIVEN two classes that depend on each other, one through a lazy marker that names the other in a
  string
- WHEN the container registers both and resolves the first
- THEN it MUST return an instance whose lazy dependency yields the second class

#### Scenario: a configuration class reads its bases' fields

- GIVEN a configuration class whose base declares an annotated field
- WHEN it is built from a mapping that sets the field
- THEN the field MUST take the mapping's value and its dictionary form MUST include it

#### Scenario: a name known only to type checkers does not stop resolution

- GIVEN a constructor with one injected dependency and two parameters with defaults, annotated by a
  name imported only for type checking, one alone and one inside an injection marker
- WHEN the container registers and resolves it
- THEN registration and resolution MUST succeed, the dependency MUST be injected and both
  parameters MUST keep their defaults
