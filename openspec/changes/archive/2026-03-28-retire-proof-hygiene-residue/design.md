# Design: Retire proof hygiene residue

## Context

This cleanup sits inside the proof-baseline surface, not product behavior:

1. full CI currently rewrites archived OpenSpec Markdown because some snapshots still carry UTF-8
   BOM markers;
1. full policy currently fails on helper-docstring and lint drift in governed MCP modules; and
1. those failures create noisy worktree churn that obscures the real remaining proof baseline.

______________________________________________________________________

## Decisions

1. Treat recurring autofix residue as tracked debt.
   If a proof hook rewrites the same tracked files on every run, that normalized state belongs in
   the repository instead of in ephemeral CI workspaces.
1. Keep MCP hygiene fixes behavior-preserving.
   Docstring, formatter, and lint fixes may change comments, wrapping, or local helper structure,
   but they must not alter runtime semantics or public API behavior.
1. Prefer the smallest explicit lint resolution.
   Where an existing function is already intentionally exempted for complexity, extending the local
   waiver is acceptable when it avoids unrelated runtime refactors.
1. Verify at the proof surface that failed.
   Targeted `pydoclint` and `ruff` checks come first, then the broader proof lanes are rerun to
   measure the remaining baseline.

______________________________________________________________________

## Verification

- `openspec validate --changes`
- `python -m pydoclint.main --config pyproject.toml packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/catalog.py packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/spec.py packages/di-effect-tooling/src/di_effect_tooling/repo/env.py`
- `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py tests/unit/di_effect_tooling/test_mcp_cli.py`
- `python -m scripts.run.run_policy --mode full`
- `python -m scripts.run.run_ci_pipeline --mode full`
