# Proposal: Declare the Decision Index Line Ceiling for This Repository

## Why

Under ETHOS 0.3.0-beta.1 the docs health check holds a directory README to the paradigm
parameter `size.index_nonblank_lines`, default 100. The decision record index
`docs/decisions/README.md` lists one row per decision record, as the docs registry requires,
so its nonblank line count grows with every accepted record and crossed the default at
DR-0085. ETHOS provides the repository's own binding for this parameter in
`.ethos/rules.toml`; declaring the value with a reason keeps the index complete without
compressing it to fit.

## What Changes

- Add `.ethos/rules.toml` with `[paradigm.size] index_nonblank_lines = 200` and a reason in
  `[paradigm.size.reasons]`: the decision index has one row per record and grows with every
  accepted record.
- Write this Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change sets a repository paradigm parameter and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `.ethos/rules.toml` (new), `openspec/changes/paradigm-index-ceiling/` (this Change).
- No package, test or behaviour changes. The docs health check reads the raised value only
  for this repository's index README.
