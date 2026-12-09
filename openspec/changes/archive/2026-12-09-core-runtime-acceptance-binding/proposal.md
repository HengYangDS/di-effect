# Proposal

## Why

`core-runtime` states six requirements in nineteen scenarios, and no scenario names the test that
falsifies it. Read against the product and its tests, three of its statements describe behaviour
the product does not have:

- `Bounded Gathering Preserves Order And Cleanup` has neither an implementation nor a test. The
  repository's only gather is the injector's private `_gather`, which has no concurrency limit and
  cancels its siblings at the first failure, while the requirement asks for a limit and for every
  child to finish first. It entered with a convergence Change whose evidence came from another
  repository.
- `Scope Cleanup Disposes Each Resource Once` asks for one error that counts and names the failed
  instances, and for one disposal per instance whatever the key. DR-0005 records, and the scope
  does, the failure itself or one exception group for several, and one run of each declared
  teardown, which an alias shares.
- A scenario of `Registry Versions Stay Valid For The Scopes That Hold Them` asks a failed disposal
  to keep the version and cache until a retry. The Change that introduced declared teardowns chose
  the opposite: the failure is raised once the release completes, and the release stands.

Several of the tests that would be bound also passed against a product that broke a clause they
were meant to check.

## What Changes

- Every scenario of `core-runtime` names the tests that falsify it, in an `Acceptance:` line, and
  `openspec/config.yaml` states the line's form. A repository test refuses a scenario of a bound
  capability that has none, or that names a test the tree does not hold.
- `Bounded Gathering Preserves Order And Cleanup` is removed, with the Purpose's mention of it.
- The cleanup requirement and the failed-disposal clause are restated as the recorded decisions
  and the product behave, and a scenario for several failures joins the cleanup requirement.
- Tests are added or tightened where a clause went unchecked: the shared instance, several
  failures, one failure, the current version in a new scope, custody during unwinding, the
  map-backend errors and report, and model validation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `core-runtime`: five requirements gain the acceptance their scenarios name, two of them restated
  where they described behaviour that the product and its recorded decisions do not have; one
  requirement is removed. No product code changes.

## Impact

- `openspec/specs/core-runtime/spec.md`: one requirement removed, two restated, seventeen
  acceptance lines. `openspec/config.yaml`: one rule for the line.
- Tests: two new unit tests, seven tightened, and one repository test that keeps bound capabilities
  bound.
- Out of scope: the other eleven capabilities, which join the binding one Change at a time, and the
  behaviour of the injector's `_gather`.
