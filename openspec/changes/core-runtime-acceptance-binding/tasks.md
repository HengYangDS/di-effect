# Tasks

## 1. The binding

- [x] 1.1 In the delta, add an `Acceptance:` line naming the falsifying tests to every scenario of
      `core-runtime`, and state the line's form in `openspec/config.yaml`. Verify: each of the
      seventeen scenarios names at least one test, and every named test passes.
- [x] 1.2 Remove `Bounded Gathering Preserves Order And Cleanup` through the delta, and its mention
      from the Purpose. Verify: the delta removes it and restates the other five, and
      `openspec validate --strict` passes.
- [x] 1.3 Add `test_an_instance_reached_through_an_alias_is_disposed_once` for the request, session
      and singleton lifetimes. Verify: it passes, and it fails when the two names are registered
      separately.
- [x] 1.4 Restate the cleanup requirement and the failed-disposal clause as the recorded decisions
      state them, add the several-failures scenario with
      `test_several_failing_teardowns_are_raised_as_one_group`, and rewrite
      `test_a_failing_teardown_does_not_stop_the_others` so its failing teardown closes first.
      Verify: the rewritten test fails against a teardown that stops at the first failure, and the
      new one fails against a teardown that raises only the first failure.
- [x] 1.5 Tighten the generation, cancellation, Pydantic and map-backend tests whose clauses went
      unchecked, and name in each scenario the existing tests that check its other clauses.
      Verify: the tightened tests pass, and the Pydantic and map-backend ones fail against the
      product breaks they passed before.

## 2. The check

- [x] 2.1 Add `tests/unit/repository/test_spec_acceptance.py`, which refuses a scenario of a bound
      capability without an `Acceptance:` line or naming a test the tree does not hold, reading the
      spec as it stands once the active Changes are archived and refusing a heading it does not
      read. Verify: it passes before and after a rehearsed archive, and it fails when one line is
      removed, one name misspelt, or a section heading spelt in lower case.

## 3. Gates

- [x] 3.1 Run the repository's full proof through ETHOS on the final commit and verify that every
      gate passes.
- [x] 3.2 Run `openspec validate core-runtime-acceptance-binding --strict` and verify that it
      passes.
