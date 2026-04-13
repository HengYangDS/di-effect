# Design: Structured CLI report payloads

## Context

The repository has one stable human-facing report layout, but the underlying section structure is
not preserved across CLI surfaces. Check scripts, MCP tooling, and resource commands therefore need
to choose between readable text and reusable metadata.

The underlying requirement is simple:

- define report sections once;
- render human text from those same sections; and
- attach the structured sections only when the output channel can carry machine metadata safely.

______________________________________________________________________

## Decisions

1. Shared section payloads live in the presentation layer.
   `di_effect_tooling.cli.presentation` becomes the only place that knows how to build and render
   structured report sections.
1. Human-readable output stays canonical.
   The rendered text still comes from the existing report layout. Structured payloads are an
   additional machine surface, not a replacement.
1. `emit_report(...)` emits extra fields only in JSON mode.
   Plain stream output must not gain JSON noise or inline metadata blobs.
1. Avoid new shims or alias re-exports.
   The reporting layer keeps real helper functions for the new structured report behavior and does
   not introduce backend-style forwarding wrappers.

______________________________________________________________________

## Verification

- `python -m pytest tests/unit/di_effect_tooling/test_output.py tests/unit/di_effect_cli/test_resources_commands.py tests/unit/di_effect_tooling/test_mcp_cli.py tests/unit/scripts/test_check_error_outputs.py tests/unit/scripts/test_check_usage_outputs.py -q --no-cov`
- `python -m di_effect_tooling.mcp smoke --use-ai-config --servers openspec`
- `python -m di_effect_tooling.mcp smoke --use-ai-config --servers di-effect-agents,di-effect-runbook,di-effect-ssot`
- `python -m scripts.run.run_policy --mode fast --changed-only`
