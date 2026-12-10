# Proposal: Bind Layer Direction To The Checks That Falsify It

## Why

`layer-direction` states two requirements and seven scenarios, and no scenario names a test. What
enforces them lives in `.config/checks/import-linter/import-linter.toml` and runs in `nox -s
imports`, so a rule that the contract file loses, or a package that starts importing across a layer,
is caught only if that session runs and reads the contract as intended. The other bound capability,
`core-runtime`, names a test on each of its 28 scenarios, 41 references in all; this one names none, and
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
  resolve to one authority. A scan of every function in the packages, `examples/` and `tools/` that
  returns one call to an imported name with the same parameters, in order, and that another module
  imports, finds eight shapes. The Change adds the scan, and an allowlist in the contract file that
  names each retained shape, the authority it ends at, and why it stays.
- A new test reads every statically imported third-party root of each package and asserts a
  declared distribution provides it, which is what the dependency scenario asks and what the
  existing name-loading test could not see.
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
- One clause stays unbound and is named in the design: that package or tool surfaces must not
  restate the five core layers. The architecture page restates them as documentation, and a scan
  that refused it would refuse the page that explains the rule.
