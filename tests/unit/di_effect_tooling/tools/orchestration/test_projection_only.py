"""Repo-wide guard for package-owned orchestration workflow projections."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests._factories import repository_root

# ============================================================================
# Private Helpers
# ============================================================================


def _workflow_root(root: Path, name: str) -> Path:
    """Return one package-owned orchestration workflow root."""
    return (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'tools'
        / name
        / 'workflows'
    )


# ============================================================================
# Tests
# ============================================================================


def test_orchestration_tool_entrypoints_are_projection_only() -> None:
    root = repository_root()
    entrypoint_dirs = (
        _workflow_root(root, 'airflow'),
        _workflow_root(root, 'dagster'),
        _workflow_root(root, 'dolphinscheduler'),
        _workflow_root(root, 'prefect'),
    )
    forbidden = (
        'from di_effect_data.pipeline.dsl.steps import',
        '_build_quant_daily_pipeline',
        '_build_quant_daily_airflow_pipeline',
        'build_hot_path_l1_skeleton_spec',
        'build_hot_path_reconcile_spec',
        '@step(',
        'PythonOperator',
        '@dag(',
        'from dagster import op',
        'from dagster import asset',
        'AirflowAdapter(',
        'DagsterAdapter(',
        'PrefectAdapter(',
        'DolphinSchedulerAdapter(',
        '@op',
        '@asset',
        'from prefect import flow',
        'from prefect import task',
        '@flow',
        '@task',
    )
    precompile_tokens = (
        'compile_orchestration_source(',
        'compiled_source(',
        '_projection_bundle(',
    )
    offenders = []
    missing_precompile = []

    for directory in entrypoint_dirs:
        for path in sorted(directory.rglob('*.py')):
            if path.name == '__init__.py':
                continue
            text = path.read_text(encoding='utf-8')
            if any(token in text for token in forbidden):
                offenders.append(path.relative_to(root).as_posix())
            if not any(token in text for token in precompile_tokens):
                missing_precompile.append(path.relative_to(root).as_posix())
            if 'build_projection_bundle(' in text and not any(
                token in text for token in precompile_tokens
            ):
                offenders.append(path.relative_to(root).as_posix())
            if '.export(spec' in text:
                offenders.append(path.relative_to(root).as_posix())

    assert offenders == []
    assert missing_precompile == []
