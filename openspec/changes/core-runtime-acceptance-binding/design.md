# Design

## Context

See `proposal.md` for why and the spec delta for the obligation. The spec carries 77 requirements
across twelve capabilities; none of them names a test (measured: no `specs/*/spec.md` matches
`test_`, `tests/` or `Verify`). This Change establishes the form on `core-runtime` — six
requirements and nineteen scenarios before it, five and seventeen after — and adds the check that
keeps a bound capability bound.

## Goals / Non-Goals

**Goals:**

- Every scenario of `core-runtime` names an existing test that falsifies it.
- A capability's binding cannot silently rot: a scenario without a named test, or a name that no
  longer exists, fails a repository test.

**Non-Goals:**

- Binding the other eleven capabilities here; each joins through its own Change.
- Changing product behaviour, apart from removing a requirement nothing implements.

## Decisions

### D1 — The binding lives in the scenario

Each scenario ends with `- Acceptance: <module>::<test>`, and several tests are a comma-separated
list. Alternatives: a separate map file (a second ledger that drifts from the spec) or a marker in
the test (the spec then cannot be read alone). The spec is where a reader looks for what an
obligation is and how it is known to hold, so the two sit together.

### D2 — A repository test refuses an incomplete binding

`tests/unit/repository/test_spec_acceptance.py` requires an `Acceptance:` line in every scenario
of a bound capability, and requires every name in it to be a top-level `test_` function of a module
under `tests/`. It reads the spec as it stands once every active Change is archived: the main spec
with each active delta's removals dropped and its modified and added requirements in place. Gates
run on the tree, not on the archived projection, so the commit that binds a capability passes
before its archive; and a later Change that modifies a bound requirement must keep its scenarios
bound before it lands. Renamed requirements are not followed; a Change that renames a bound one
extends the reader. The bound capabilities are one tuple in that test; a capability joins it in the
Change that binds its scenarios. A list rather than an all-or-nothing rule, because an unbound
capability is known debt with a named next step, not a silent pass.

Surveyed first: OpenSpec 2.3.0, whose commands validate, show and archive specs but link no
scenario to a test; the installed skills, whose `spec-aligner` is a review procedure rather than a
check; the skills library and the CLI catalogue, with no match. pytest-bdd would make scenarios
executable, but it asks for a step definition for every line and a second spec form, which this
repository does not use.

### D3 — The bounded-gather requirement is removed

The owner chose removal on 2026-12-09, when the finding was put to the owner. Evidence: no gather
with a concurrency limit exists anywhere in `packages/`; the injector's `_gather` deliberately
cancels its siblings at the first failure, which is right for dependency resolution; and the
requirement's provenance is another repository's evidence, imported by
`tooling-core-runtime-convergence`.
Keeping it would leave the spec claiming behaviour the product lacks; implementing it would add a
public API with no caller. The delta records the removal with its reason, and the Purpose loses the
mention.

### D4 — The shared-instance scenario gains its test

`Scope Cleanup Disposes Each Resource Once` says one instance reached through two keys is disposed
once. The scope attaches a teardown per registration a key resolves to, and an alias resolves to
the same registration and the same cached instance, so the second name is a teardown-free read.
The new test resolves the instance through its alias inside one request scope and asserts one
close, in each of the request, session and singleton lifetimes; registering the two names
separately instead disposes it twice, which is what makes the test able to fail.

### D5 — The cleanup requirement states the recorded failure form

The requirement asked for one error that states how many instances failed and names them. DR-0005
(version 2.4, amended 2026-12-01) records the opposite choice, and the scope implements it: one
failure is raised as it is, several as one `ExceptionGroup`, each keeping its own traceback. The
spec follows the decision record; the requirement is restated, and a scenario for several failures
joins it with a scope-level test. The test bound to one failure,
`test_a_failing_teardown_does_not_stop_the_others`, failed last of its two teardowns, so a scope
that stopped at the first failure would still have passed it. It now resolves the two so that the
failing one is closed first, and a teardown that stops at the first failure fails it.

## Risks / Trade-offs

- Renaming a bound test leaves a stale name in the spec, which the check refuses. That is the
  point; the repair is one line in the spec.
- The check proves a named test exists, not that it ran. The `behavior` gate runs the tree; the
  DuckLake change set the pattern for a gate that must show its subject ran, and extending that
  pattern to the other gates is the next Change of this family.
- The check proves a named test exists, not that it falsifies its scenario. That judgement is made
  when a binding is written and reviewed; this Change made it by breaking the product or the test
  for each new or rewritten test and seeing it fail.
- The check reads OpenSpec's delta headings itself, so a delta operation that a later OpenSpec
  release adds goes unread until the reader learns it. For this Change the check was run on both
  sides of its archive, rehearsed on a copy with the official command.
- Removing a requirement loses its text from the live spec; the archived delta keeps it.
