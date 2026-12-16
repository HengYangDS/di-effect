# Proposal: Drop the Pixi Ignores

## Why

The Markdown lint and Prettier ignore lists still exclude `.pixi/**`. The repository has used mise
and uv since it was derived from its product, and nothing creates a `.pixi` directory: no manifest,
task or tracked file names one. An exclusion that matches nothing tells a reader that such a
directory can appear here.

## What Changes

- Remove `.pixi/**` from `.config/checks/markdownlint-cli2/.markdownlint-cli2.yaml`.
- Remove `../../../.pixi/**` from `.config/checks/prettier/prettierignore`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Two check settings. No file is checked differently, because no `.pixi` directory exists; no code,
  accepted requirement or generated file changes.
