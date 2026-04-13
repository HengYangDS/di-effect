# Proposal: Speed up MCP render contract

______________________________________________________________________

## Why

`check_mcp_render_contract.py` is still one of the slower proof steps in full policy mode. Direct
measurements before this round showed the checker taking about `5.589s`, and profiling showed the
cost was dominated by repeated repo-env resolution inside repeated `render_template_text()` calls.
The checker re-rendered the same base template, the same component resources, and the same profile
composition work multiple times per invocation, then reloaded target rules again during local-client
adaptation.

Those costs do not increase proof coverage. The invariant is still the same catalog, profile, and
local-client contract validation surface. This round targets redundant render work inside one
checker invocation, not scope reduction.

______________________________________________________________________

## What Changes

In scope:

- build one reusable render context per checker invocation
- cache rendered base-template, component-resource, profile-overlay, and merged profile payloads
- reuse loaded target rules during local-client adaptation checks
- add regression coverage for render-cache reuse and target-rule reuse

Out of scope:

- changing MCP catalog, profile, or local-client target semantics
- narrowing the contract profile surface or skipping any validation class
- introducing a parallel worker model for this checker

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=the full proof lane may accelerate `check_mcp_render_contract.py`
  through one per-invocation render context, cache-backed base/component/profile payload reuse, and
  reused target rules as long as catalog, profile, and local-client contract findings remain
  unchanged; facet:lifecycle=validation,runtime; facet:surface=cli; facet:execution=host;
  facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [scripts/checks/check_mcp_render_contract.py](../../../../scripts/checks/check_mcp_render_contract.py)
  - [tests/unit/scripts/test_check_mcp_render_contract.py](../../../../tests/unit/scripts/test_check_mcp_render_contract.py)
  - `openspec/changes/speed-up-mcp-render-contract/`

- Interfaces, migrations, or operational risks:

  - cached component and profile payload reuse must not introduce cross-profile aliasing or stale
    mutation across target-adaptation checks
