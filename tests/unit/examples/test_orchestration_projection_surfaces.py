"""Guards for orchestrator-facing docs and examples."""

# ============================================================================
# Imports
# ============================================================================

from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_orchestrator_docs_and_examples_precompile_before_projection() -> None:
    root = repository_root()
    guarded_surfaces = {
        'docs/guides/data-platform/appendix.md',
        'docs/guides/data-platform/connectors/quant-daily-e2e.md',
        'docs/guides/data-platform/quant-platform-blueprint.md',
        'examples/data_platform/README.md',
        'examples/data_platform/hot_path/README.md',
        'examples/data_platform/orchestration/README.md',
        'examples/data_platform/quant/README.md',
        'examples/data_platform/quant/_daily_factor_pipeline/_projections.py',
        'examples/data_platform/hot_path/_projections.py',
        'examples/data_platform/quant/_daily_factor_pipeline/_airflow/execution.py',
    }
    offenders = []
    missing_precompile = []
    precompile_tokens = (
        'compile_orchestration_source(',
        'compiled_source(',
    )

    for relative in sorted(guarded_surfaces):
        text = (root / relative).read_text(encoding='utf-8')
        if '.export(spec' in text:
            offenders.append(relative)
        if not any(token in text for token in precompile_tokens):
            missing_precompile.append(relative)
        if 'build_projection_bundle(' in text and not any(
            token in text for token in precompile_tokens
        ):
            offenders.append(relative)

    assert offenders == []
    assert missing_precompile == []
