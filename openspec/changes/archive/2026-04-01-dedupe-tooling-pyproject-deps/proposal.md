# Proposal: Dedupe tooling pyproject runtime dependencies

## Why

The `di-effect-tooling` package metadata currently lists `pyyaml>=5.4` twice in
`[project].dependencies`. The duplicate does not encode a separate marker or install variant, so it
only creates metadata drift and noisy post-merge validation.

This change restores one canonical runtime dependency entry so package metadata, local policy
checks, and install surfaces agree again.

______________________________________________________________________

## What Changes

In scope:

- remove the duplicate `pyyaml>=5.4` runtime dependency from
  `packages/di-effect-tooling/pyproject.toml`
- add an OpenSpec delta that records the single-entry rule for canonical runtime dependency
  metadata

Out of scope:

- changing `pyyaml` versions, markers, or extras
- changing package or module dependency contracts
- changing MCP evidence or post-merge policy routing

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: change=package metadata MUST keep one canonical runtime dependency entry per
  requirement name unless marker-distinct variants are semantically required

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/pyproject.toml`
  - `openspec/changes/dedupe-tooling-pyproject-deps/specs/package-isolation/spec.md`

- Interfaces, migrations, or operational risks:

  - no interface or migration impact; risk is limited to package metadata normalization
