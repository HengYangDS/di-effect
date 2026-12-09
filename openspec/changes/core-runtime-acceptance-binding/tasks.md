# Tasks

## 1. The binding

- [x] 1.1 Add an `Acceptance:` line naming the falsifying test to every scenario of
      `openspec/specs/core-runtime/spec.md`. Verify: each of the seventeen scenarios names at least
      one test, and every named test passes.
- [x] 1.2 Remove `Bounded Gathering Preserves Order And Cleanup` and its mention in the Purpose.
      Verify: the spec holds five requirements, and `openspec validate --strict` passes.
- [x] 1.3 Add `test_an_instance_reached_through_an_alias_is_disposed_once` for the request, session
      and singleton lifetimes. Verify: it passes, and it fails when the two names are registered
      separately.
- [x] 1.4 Restate `Scope Cleanup Disposes Each Resource Once` as DR-0005 records it, add the
      several-failures scenario with `test_several_failing_teardowns_are_raised_as_one_group`, and
      rewrite `test_a_failing_teardown_does_not_stop_the_others` so its failing teardown closes
      first. Verify: the rewritten test fails against a teardown that stops at the first failure,
      and the new one fails against a teardown that raises only the first failure.

## 2. The check

- [x] 2.1 Add `tests/unit/repository/test_spec_acceptance.py`, which refuses a scenario of a bound
      capability without an `Acceptance:` line or naming a test the tree does not hold, reading the
      spec as it stands once the active Changes are archived. Verify: it passes before and after a
      rehearsed archive, and it fails when one line is removed or one name misspelt.

## 3. Gates

- [ ] 3.1 Run the repository's full proof through ETHOS on the final commit and verify that every
      gate passes.
- [x] 3.2 Run `openspec validate core-runtime-acceptance-binding --strict` and verify that it
      passes.
