# Proposal: Text Boundary Test Writes Push Fix

## Why

The maintainer push full policy gate found direct JSON and TOML fixture writes in tests introduced
by the current `dev` closeout stack:

- `tests/unit/di_effect_tooling/test_mcp_servers_ssot.py`
- `tests/unit/di_effect_tooling/docs/test_manifest.py`

The text-boundary policy requires tests to route structured fixture writes through the canonical
test helpers so JSON/TOML semantics stay centralized.

## What Changes

- Replace the direct JSON fixture write with `tests._json.write_json_mapping_file`.
- Replace direct TOML text fixture writes with `tests._toml.write_toml_text_file`.
- Preserve the same fixture payloads and test assertions.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=text-boundary-test-fixture-writes; reuse=extend; change=proof-lane
  tests must write JSON and TOML fixtures through canonical test helpers instead of direct
  `Path.write_text(...)` calls; facet:surface=cli; facet:lifecycle=validation;
  facet:authority=repo-local

## Non-Goals

- No change to DocOS manifest generation.
- No change to MCP SSOT subject tools.
- No change to production JSON or TOML writers.

## Impact

- The full policy text-boundary gate can validate the current dev closeout stack before maintainer
  publication.
