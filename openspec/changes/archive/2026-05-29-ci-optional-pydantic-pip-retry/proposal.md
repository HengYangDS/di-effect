# Proposal: CI Optional Pydantic Pip Retry

## Why

Hosted GitLab `tests-pydantic` failed while installing the optional pydantic lock into its isolated
venv. The trace showed a PyPI wheel download `IncompleteRead` during pip install, not a test
failure. The optional smoke script invokes pip directly, so a transient read break can
fail the lane even though a retry would reuse already downloaded artifacts and continue.

## What Changes

- Add bounded retry around pip install commands in `.config/ci/run_optional_pydantic_smoke.sh`.
- Keep the isolated optional pydantic venv and lockfile contract unchanged.
- Cover the retry wrapper in CI bootstrap tests.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=hosted-ci-optional-pydantic-runtime; reuse=extend; change=optional
  pydantic CI smoke installs must use bounded pip retry inside their isolated venv before running
  tests; facet:surface=cli; facet:lifecycle=validation

## Non-Goals

- No dependency version change.
- No change to pydantic optionality.
- No broad CI job redesign.
