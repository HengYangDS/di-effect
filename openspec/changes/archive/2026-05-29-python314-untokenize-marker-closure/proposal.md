# Proposal: Python 3.14 Untokenize Marker Closure

## Why

Hosted GitLab proved that the Python 3.14 portability lane can fail before repo tests run when the
dev lock installs `docformatter==1.7.5` and its `untokenize==0.1.1` transitive dependency.
`untokenize` fails to build on Python 3.14, while the repo-owned docformatter command already skips
execution on Python `>=3.14`.

That is a dependency-boundary defect, not a reason to retry CI or add another compatibility layer:
the runtime surface excludes docformatter on Python 3.14, so the dev-requirements SSOT and lock must
exclude it from that interpreter too.

## What Changes

- Move `docformatter==1.7.5` to a `>=3.12,<3.14` dev-requirements marker.
- Regenerate the canonical dev requirements manifest and lock from the existing requirements flow.
- Add regression tests that keep `docformatter` and `untokenize` out of Python 3.14 lock evidence.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-python-portability; reuse=extend; change=host-only dev
  tools that are disabled for Python 3.14 must also be excluded from Python 3.14 dependency lock
  installation; facet:surface=schema; facet:lifecycle=validation

## Non-Goals

- No Python 3.15 support claim.
- No Cyclopts migration.
- No pydantic optionality change.
- No dependency-management system replacement.
