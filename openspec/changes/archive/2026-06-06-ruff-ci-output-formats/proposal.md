# Expose Ruff CI Output Formats

## Summary

Expose Ruff's machine-readable and CI-native diagnostic output formats, artifact output files, and
check-mode rule/fix controls through the canonical repository Ruff wrapper.

## Why

The repository already routes Ruff through `di-effect repo check quality ruff`, but the wrapper did
not expose Ruff's `--output-format` and report-file capabilities. Hosted CI therefore could not
request native GitHub/GitLab annotations or durable SARIF/JUnit/JSON artifacts through the canonical
command surface without bypassing repository policy.

## What Changes

- Add `--output-format`, `--output-file`, `--no-cache`, and `--force-exclude` passthrough support to
  the Ruff wrapper.
- Automatically select `github` output in GitHub Actions and `gitlab` output in GitLab CI for
  `ruff check`.
- Resolve output files under the repository root and create parent artifact directories before
  invoking Ruff.
- Expose check-mode `--select`, `--extend-select`, `--ignore`, `--exit-zero`, `--fix`, and
  `--unsafe-fixes` passthroughs for governed diagnostic and mechanical-fix lanes.
- Keep Ruff format checks unaffected by CI output-format or output-file selection.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=ruff-ci-output-formats; reuse=extend; change=canonical Ruff
  quality lane exposes CI-native output formats and check-mode rule/fix controls through the
  repository wrapper; facet:lifecycle=runtime,validation; facet:surface=python,policy,ci

## Impact

- Hosted CI can use Ruff annotations without bypassing the canonical wrapper.
- Hosted CI can persist Ruff SARIF/JUnit/JSON artifacts without bypassing the canonical wrapper.
- Strict, advisory, and mechanical-fix proof lanes can exercise non-default Ruff selectors without
  bypassing the canonical wrapper.
- Local lanes keep the same default human-readable Ruff output.
