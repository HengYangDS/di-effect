# Proposal: State That The Quality Engines Are Optional

## Why

The archived Change `data-platform-acceptance` binds the scenario "data-quality engines remain
optional probes". Its new test asserts that the guides state Great Expectations and dbt are optional
for the built-in checks. The ecosystem guide declares integrations optional in general and lists
both engines, but the sentence the test names was lost from the review-answer commit: a mutation
pass restored the guide to its pre-edit state while the test edit stayed. The archived commit
therefore carries a test that fails against the guide it reads, and the full proof stopped on it.

## What Changes

- One sentence in `docs/guides/data-platform/ecosystem-integration-mechanisms.md`: both engines are
  optional integrations, and the built-in checks run without either.
- No requirement, scenario, product or test change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- `docs/guides/data-platform/ecosystem-integration-mechanisms.md`: one sentence.
- The archived `data-platform-acceptance` test
  `tests/unit/repository/test_data_platform_claims.py::test_quality_engines_are_described_as_optional`
  passes against the guide again.
