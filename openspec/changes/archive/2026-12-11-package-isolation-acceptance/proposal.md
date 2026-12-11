# Proposal: Bind Package Shape And Boundaries To Their Tests, And Move Declared Supply Out

## Why

`package-isolation` states eleven requirements and twenty-five scenarios, and no scenario named a
test. Seven already had the test that falsifies them, in the units that read the manifests, the
package catalog, the import contracts and the built metadata. Eighteen had none; seven of those are
supply, and of the eleven left, two requirements described behaviour the repository deliberately
does not have:

- The boundary scenario required `<concept>/__init__.py` to stay "boundary-only with
  `__all__ = []`". `CONTRIBUTING.md` rule 3 says no module defines `__all__`, and none of the 204
  package `__init__.py` files does. Eight of the nine package roots are empty, and 182 of the 195
  subpackage roots. The rule that produced the clause belonged to tooling the repository has since
  retired, and the main spec still carried it.
- The prefix-family scenario said sibling `<concept>_<role>.py` modules "MUST not remain the
  steady-state structure", with no limit. Three families remain: `runtime/fingerprints/filesystem_*`
  (a concept split three ways, 12 test references), `artifacts/data_*` and `platform/target_*`. A
  check over the whole tree would fail on them today, and the archived change that introduced the
  rule recorded enforcement as a targeted ratchet for touched code, not a whole-tree migration.
- The supply requirement is about the repository's third-party supply: the lock, the pinned tools
  and the CI action pins. It is not the shape of a package, it named no test, and satisfying it
  means a supply refresh of its own.

The owner chose, at the survey of this capability, to split supply out into a capability of its own
and to handle it, with the lock refresh, in a later Change.

## What Changes

- The supply requirement moves, unchanged, to a new capability `declared-supply`; its seven
  scenarios gain no acceptance line yet, and a later Change binds them and refreshes the supply.
  Its scenarios are supply's own; `test_spec_acceptance.py` holds `declared-supply` to the same
  binding once that Change adds it to `BOUND`.
- The namespace requirement keeps its subject and says the boundary clause the repository holds:
  no code, no public name, no `__all__`; the prefix family becomes a declared exception with a
  reason and a removal condition, and the test refuses a family absent from that declaration.
- Every remaining scenario names the tests that falsify it. Nine tests and two restatements cover
  what had none: duplicate requirements within one list; the boundary-only package roots and root
  symbol imports; the declared prefix families; a package's own wheel installed alone and imported;
  deptry's refusal of an undeclared import; the manifest Python range; a missing interpreter failing
  its session; the declared setup creating the environment on the declared interpreter; the
  changelog section of the released version; and the licence expression in a built wheel.
- `tests/unit/repository/test_spec_acceptance.py` adds `package-isolation` to `BOUND`.

Out of scope: moving the three prefix families, refreshing the lock, the tool pins or the CI action
pins, and changing product code.

## Capabilities

### New Capabilities

- `declared-supply`: the supply requirement moves here unchanged; binding and refresh wait for a
  Change of their own.

### Modified Capabilities

- `package-isolation`: ten requirements gain acceptance lines, two restated where they described
  behaviour the repository does not have or does not enforce over the whole tree; one requirement
  is removed and moves to `declared-supply`.

## Impact

- Specs: `openspec/specs/package-isolation/spec.md` and the new
  `openspec/specs/declared-supply/spec.md`.
- Tests: one new module, `tests/unit/repository/test_package_isolation.py`; one new test in
  `tests/unit/repository/test_interpreter_matrix.py`, one in `test_license_declaration.py`; one
  line in `test_spec_acceptance.py`.
- The new tests start a process: `uv` for a single-package install, `deptry`, and `nox` for a
  missing interpreter, each under a few seconds.
- No product code changes, no dependency changes.
