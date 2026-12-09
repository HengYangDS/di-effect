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
- Changing product behaviour. Where the spec and the product disagree, a recorded decision settles
  which one moves; here it is the spec each time.

## Decisions

### D1 — The binding lives in the scenario

Each scenario ends with `- Acceptance: <module>::<test>`, and several tests are a comma-separated
list. Alternatives: a separate map file (a second ledger that drifts from the spec) or a marker in
the test (the spec then cannot be read alone). The spec is where a reader looks for what an
obligation is and how it is known to hold, so the two sit together. `openspec/config.yaml` states
the form beside its rule that requirements describe behaviour: the line is the one place a spec
names tests.

### D2 — A repository test refuses an incomplete binding

`tests/unit/repository/test_spec_acceptance.py` requires an `Acceptance:` line in every scenario
of a bound capability, and requires every name in it to be a top-level `test_` function of a
`test_*.py` module under `tests/`. It reads the spec as it stands once every active Change is
archived: the main spec with each active delta's removals dropped and its modified and added
requirements in place, in OpenSpec's order. Gates run on the tree, not on the archived projection,
so the commit that binds a capability passes before its archive; and a later Change that modifies
a bound requirement must keep its scenarios bound before it lands.

The reader takes only the canonical heading spellings. Any other spelling that OpenSpec would still
read, such as a lower-case section name or a trailing space, is refused, and so is a `RENAMED`
section, so that what the reader cannot follow fails instead of passing; a Change that renames a
bound requirement teaches it the rename. The bound capabilities are one tuple in that test; a
capability joins it in the Change that binds its scenarios. A list rather than an all-or-nothing
rule, because an unbound capability is known debt with a named next step, not a silent pass.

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
`tooling-core-runtime-convergence`. Keeping it would leave the spec claiming behaviour the product
lacks; implementing it would add a public API with no caller. The delta records the removal with
its reason, and the Purpose loses the mention.

### D4 — The shared-instance scenario gains its test

`Scope Cleanup Disposes Each Resource Once` says one instance reached through two keys is disposed
once. An alias resolves to its target's registration and cached instance, so the second name is a
read with no teardown of its own. The new test resolves the instance through its alias and asserts
one close, in each of the request, session and singleton lifetimes. Registering the two names
separately gives two instances, and the test fails.

### D5 — Two requirements state the recorded behaviour

Three statements described behaviour that the product deliberately does not have, each settled by
a recorded decision. The spec follows the decisions:

- The cleanup requirement asked for one error that states how many instances failed and names
  them. DR-0005 (version 2.4, amended 2026-12-01) records one failure raised as it is and several as
  one `ExceptionGroup`, each keeping its own traceback.
- It asked for each instance to be disposed once, however many keys resolve to it. The scope runs
  each declared teardown once; an alias shares its target's instance and teardown, while two
  registrations that hand out one object each run their own.
- A registry scenario asked a failed disposal to keep the version and cache until a retry. The
  Change `resolution-and-run-boundary-repairs` (archived 2026-11-29) chose that a singleton
  teardown retired by a release runs when the transition ends, that its failure is raised then,
  and that the release stands, because a teardown that has run cannot run again. That Change
  renamed its tests and left the clause.

A scenario for several failures joins the cleanup requirement. Scenario titles stay as they were,
because OpenSpec refuses a MODIFIED block that renames a scenario; only their clauses change.

### D6 — Each binding was read clause by clause

A named test binds a scenario only if it would fail when a clause breaks. Each scenario was read
against its tests, and where a clause looked unchecked the binding gained an existing test that
checks it, or the test was tightened:

- The one-failure test closed its failing teardown last, so a scope that stopped at the first
  failure passed it; the failing teardown now closes first.
- The Pydantic test could not tell validation from returning the input, and the three map-backend
  tests read neither the error's message nor the reported selection. Each now fails against the
  product break it passed before.
- The generation test now resolves in each new scope and checks that the old scope keeps its
  cached instance, and the cancellation test checks that shutdown is still refused while the
  cancelled creation unwinds. A product break that these two assertions catch, and the old tests
  did not, was not constructed: the consumer's scope context also holds custody during the
  unwinding, so an early release inside the resolution leaves shutdown refused.

## Risks / Trade-offs

- Renaming a bound test leaves a stale name in the spec, which the check refuses. That is the
  point; the repair is one line in the spec.
- The check proves a named test exists, not that it ran. The `behavior` gate runs the tree; the
  DuckLake change set the pattern for a gate that must show its subject ran, and extending that
  pattern to the other gates is the next Change of this family.
- The check proves a named test exists, not that it falsifies its scenario. That judgement is made
  when a binding is written and reviewed, as D6 records for this one.
- The reader refuses heading spellings and operations it does not follow, so a delta that OpenSpec
  accepts can fail the check until the reader learns it; that is the safe direction. For this
  Change the check was run on both sides of its archive, rehearsed on a copy with the official
  command.
- Between this Change's commit and its archive the live spec's Purpose no longer names gathering
  while the requirement is still there; the two commits land together.
- Removing a requirement loses its text from the live spec; the archived delta keeps it.
