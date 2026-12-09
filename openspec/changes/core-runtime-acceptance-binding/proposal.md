# Proposal

## Why

`core-runtime` states six requirements in nineteen scenarios, and no scenario names the test that
falsifies it. One of them, `Bounded Gathering Preserves Order And Cleanup`, has neither an
implementation nor a test: the repository's only gather is the injector's private `_gather`, which
has no concurrency limit, cancels its siblings at the first failure and cannot take one awaitable
twice — the opposite of what the requirement states. It entered with a convergence Change whose
evidence came from another repository. Another, `Scope Cleanup Disposes Each Resource Once`, asks
for one error that counts and names the failed instances, while DR-0005 records, and the scope
raises, the failure itself or one exception group for several.

## What Changes

- Every scenario of `core-runtime` names the test that falsifies it, in an `Acceptance:` line.
  A repository test refuses a scenario of a bound capability that has none, or that names a test
  the tree does not hold.
- `Bounded Gathering Preserves Order And Cleanup` is removed, with the Purpose's mention of it.
- `Scope Cleanup Disposes Each Resource Once` states the failure form that DR-0005 records and
  gains a scenario for several failures. Its shared-instance scenario gains the test it lacked, and
  the test of one failure is rewritten so that it can fail.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `core-runtime`: five requirements keep their behaviour and gain the acceptance their scenarios
  name, one of them restated as the product and DR-0005 already behave; one requirement is removed.

## Impact

- `openspec/specs/core-runtime/spec.md`: one removed requirement, one restated, seventeen
  acceptance lines.
- Tests: two unit tests for the shared instance and for several failures, one rewritten for one
  failure, and one repository test that keeps bound capabilities bound.
- Out of scope: the other eleven capabilities, which join the binding one Change at a time, and the
  behaviour of the injector's `_gather`.
