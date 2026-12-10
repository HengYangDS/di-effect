# Proposal: Bind Layer Direction To The Checks That Falsify It

## Why

`layer-direction` states two requirements and seven scenarios, and no scenario names a test. What
enforces them lives in `.config/checks/import-linter/import-linter.toml` and runs in `nox -s
imports`, so a rule that the contract file loses, or a package that starts importing across a layer,
is caught only if that session runs and reads the contract as intended. The other bound capability,
`core-runtime`, names 28 tests across its seven requirements; this one names none, and
`tests/unit/repository/test_spec_acceptance.py` holds it out of `BOUND` for that reason.

A contract file states the rule. It does not prove that the rule is what the specification says, nor
that the check fails when it is broken. Binding the scenarios means proving both, in the test suite
that the proof already runs.

## What Changes

- `tests/unit/repository/test_layer_direction.py` gains one test per scenario. Each derives its
  subjects from the declared contract file and scans the real tree, so the contract stays the one
  source of the edges; a test that should fail only when the tree breaks the declaration.
- The scenarios that say the check MUST fail name a test that scans a fixture tree and asserts the
  failure names the importing module and the imported package.
- Two scenarios need a mechanism the repository does not have today. A governed surface MUST NOT add
  a shared wrapper that only forwards parameters unchanged, and a same-module wrapper chain MUST
  resolve to one authority. A scan of every function in the nine packages that returns one call to
  an imported name with the same parameters, in order, finds four shapes: `markers/spec.py`,
  `typing/type_hints.py`, `data/quality/engines.py` and `stdlib/config/env.py`. The Change adds the
  scan, and an allowlist in the contract file that names each retained forwarding shape and why it
  stays.
- `tests/unit/repository/test_spec_acceptance.py` adds `layer-direction` to `BOUND`.
- The two requirements gain an `- Acceptance:` line on each scenario.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: both requirements gain acceptance lines; their text does not change, except where
  the allowlist has to be named.

## Impact

- Tests: one new module in `tests/unit/repository/`, and one line in `test_spec_acceptance.py`.
- Configuration: one allowlist table in the import-linter contract file, read by the new tests and
  by nothing else.
- No product code changes. No behaviour changes.
- A scenario that no test can falsify today is stated in the design and left unbound with its reason,
  rather than bound to a test that passes whatever the code does.
